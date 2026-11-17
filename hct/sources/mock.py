"""Deterministic simulated market messages, never real securities or SSI I/O.

The random draw order and JSON field order are part of the reference contract.
In particular, the discarded first bid draw below must remain for seed parity.
"""
from contextlib import closing
import csv
from datetime import datetime, timedelta
import json
import math
from pathlib import Path
import random
import sqlite3
from tempfile import TemporaryDirectory

from hct.data.clean import MessageCleaner
from hct.db import RAW_SCHEMA
from .base import RawMessage

DEFAULT_SEED = 20261116
DEFAULT_DAYS = tuple(f"2026-11-{day:02d}" for day in range(2, 7))
SYMBOLS = tuple(f"Z{a}{b}" for a in "ABCD" for b in "ABCDEFGHIJKLMNOPQRSTUVWXYZ")[:100]


def _tick(price):
    return 10 if price < 10000 else 50 if price < 50000 else 100


def _round_tick(price):
    step = _tick(price)
    return int(round(price / step) * step)


def _floor_tick(price):
    step = _tick(price)
    return int(price // step * step)


def _ceil_tick(price):
    step = _tick(price)
    return int(-(-price // step) * step)


def _timestamp(day, minute, second, milliseconds=0):
    value = datetime.fromisoformat(day) + timedelta(minutes=minute, seconds=second, milliseconds=milliseconds)
    return value.strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]


def _envelope(day, symbol, prices, exchange_time, last, total_volume, bids, asks):
    def pad(levels, field):
        values = [level[field] for level in levels][:10]
        return values + [0] * (10 - len(values))
    return json.dumps({"_type": "QuoteMessage", "type": "quote",
                       "trading_time": day.replace("-", "/") + " " + exchange_time,
                       "symbol": symbol, "bid_prices": pad(bids, 0), "bid_volumes": pad(bids, 1),
                       "ask_prices": pad(asks, 0), "ask_volumes": pad(asks, 1)})


class MockSource:
    """Repeatable replay source and writer, with an isolated local RNG.

    write() replaces only the explicitly supplied mock destination. messages()
    starts a fresh deterministic replay; use a fresh source/cleaner per pass.
    """
    def __init__(self, days=DEFAULT_DAYS, seed=DEFAULT_SEED, faults=True):
        self.days = tuple(days)
        if not self.days or list(self.days) != sorted(set(self.days)):
            raise ValueError("Danh sách ngày mô phỏng phải tăng dần và không rỗng")
        for day in self.days:
            datetime.strptime(day, "%Y-%m-%d")
        self.seed, self.faults = seed, faults
        self._cleaner = MessageCleaner()

    def to_book_event(self, raw, ctx):
        return self._cleaner.to_book_event(raw, ctx)

    def _dataset(self):
        rng = random.Random(self.seed)
        base = {symbol: (rng.lognormvariate(math.log(30000), .6),
                         rng.lognormvariate(math.log(1.2e6), .7)) for symbol in SYMBOLS}
        minutes = list(range(9 * 60 + 15, 11 * 60 + 30)) + list(range(13 * 60, 14 * 60 + 30))
        daily, messages, logs, truth, master = [], [], [], [], []
        first_day = datetime.fromisoformat(self.days[0])
        history, offset = [], 0
        while len(history) < 25:
            offset += 1
            previous = first_day - timedelta(days=offset)
            if previous.weekday() < 5:
                history.append(previous.strftime("%Y-%m-%d"))
        for day in history:
            for symbol in SYMBOLS:
                ref = _round_tick(base[symbol][0])
                daily.append((day, symbol, ref, ref, ref, ref,
                              int(base[symbol][1] * rng.lognormvariate(0, .25)), 0.0))
        for day_index, day in enumerate(self.days):
            updates = []
            for symbol in SYMBOLS:
                ref = _round_tick(base[symbol][0] * math.exp(rng.gauss(0, .02)))
                ceiling, floor = _floor_tick(ref * 1.07), _ceil_tick(ref * .93)
                prices = {"ref": ref, "ceil": ceiling, "floor": floor}
                vbar = base[symbol][1]
                draw = rng.random()
                side = "CEIL" if draw < .28 else "FLOOR" if draw < .36 else None
                start = rng.choice(minutes[15:200]) if side else None
                theta = rng.gauss(0, 1)
                queue = vbar * .15 * math.exp(.8 * theta + .3 * rng.gauss(0, 1)) if side else 0
                broke, total, last, last_queue = False, 0, ref, None
                for minute in minutes:
                    total += int(vbar / 330 * rng.random() * 2)
                    if side and minute >= start and not broke:
                        queue *= math.exp(.012 * theta + rng.gauss(0, .10))
                        hazard = .003 * math.exp(-.9 * theta)
                        if rng.random() < hazard or queue < .03 * vbar:
                            broke = True
                    if side and minute >= start and not broke:
                        quantity = max(int(queue), 100)
                        if last_queue is None or abs(quantity - last_queue) / last_queue > .03:
                            last_queue = quantity
                            second = rng.randint(0, 59)
                            limit = ceiling if side == "CEIL" else floor
                            direction = -1 if side == "CEIL" else 1
                            levels = [(limit, quantity),
                                      (limit + direction * _tick(limit), int(quantity * .05) + 10),
                                      (limit + direction * 2 * _tick(limit), int(quantity * .03) + 5)]
                            bids, asks = (levels, []) if side == "CEIL" else ([], levels)
                            last = limit
                            stamp = _timestamp(day, minute, second, rng.randint(0, 900))
                            payload = _envelope(day, symbol, prices, f"{minute//60:02d}:{minute%60:02d}:{second:02d}",
                                                last, total, bids, asks)
                            updates.append((stamp, payload))
                    elif rng.random() < .6:
                        mid = int(last if side and broke else ref * (1 + rng.gauss(0, .01)))
                        mid = min(max(_round_tick(mid), floor + _tick(floor)), ceiling - _tick(ceiling))
                        step, second = _tick(mid), rng.randint(0, 59)
                        # Reference consumes three discarded bid-volume draws here.
                        for _ in range(3):
                            rng.randint(1, 50)
                        bids = [(mid - step * level, rng.randint(1, 50) * 100) for level in range(3)]
                        asks = [(mid + step * (level + 1), rng.randint(1, 50) * 100) for level in range(3)]
                        stamp = _timestamp(day, minute, second, rng.randint(0, 900))
                        updates.append((stamp, _envelope(day, symbol, prices,
                                       f"{minute//60:02d}:{minute%60:02d}:{second:02d}", mid, total, bids, asks)))
                if side:
                    truth.append((day, symbol, side, f"{start//60:02d}:{start%60:02d}", round(theta, 4), int(not broke)))
                tail = _timestamp(day, 14 * 60 + 46, rng.randint(0, 20))
                if side and not broke:
                    last_price = ceiling if side == "CEIL" else floor
                    levels = [(last_price, max(int(last_queue or 100), 100))]
                    bids, asks = (levels, []) if side == "CEIL" else ([], levels)
                else:
                    last_price = min(max(_round_tick(int(last)), floor + _tick(floor)), ceiling - _tick(ceiling))
                    bids, asks = [(last_price, 1000)], [(last_price + _tick(last_price), 1000)]
                updates.append((tail, _envelope(day, symbol, prices, tail[11:19], last_price, total, bids, asks)))
                daily.append((day, symbol, ref, ref, ref, last_price, total, 0.0))
                master.append((_timestamp(day, 510, 0), day, symbol,
                               json.dumps({"board": "HOSE", "symbol": symbol, "trading_date": day.replace("-", "/"),
                                           "ceiling": ceiling, "floor": floor, "ref_price": ref})))
            updates.sort(key=lambda update: update[0])
            noise = random.Random(self.seed + 1)
            for _ in range(30):
                minute, second = noise.choice(minutes), noise.randint(0, 59)
                updates.append((_timestamp(day, minute, second, noise.randint(0, 900)),
                                _envelope(day, "CZZ2601", None, f"{minute//60:02d}:{minute%60:02d}:{second:02d}",
                                          0, 0, [(3450, 150000)], [(3500, 180000)])))
            updates.sort(key=lambda update: update[0])
            rows = [(stamp, day, "QuoteMessage", payload) for stamp, payload in updates]
            if self.faults:
                duplicates = [(stamp[:-1] + ("9" if stamp[-1] != "9" else "8"), date, channel, payload)
                              for stamp, date, channel, payload in rows[::97]]
                rows += duplicates + [(rows[40][0], day, None, "{not json"),
                                      (rows[80][0], day, "TradeMessage", json.dumps({"_type": "TradeMessage", "type": "trade", "symbol": "ZAA", "price": 1000, "quantity": 100}))]
                rows.sort(key=lambda row: row[0])
                if day_index == 1:
                    lo, hi = _timestamp(day, 620, 0), _timestamp(day, 623, 0)
                    rows = [row for row in rows if not lo <= row[0] < hi]
                    logs.extend([(lo, "WARN", "stream_closed", "mock outage"), (hi, "INFO", "connected", "mock")])
            messages.extend(rows)
        return messages, daily, logs, truth, master

    def messages(self):
        rows, _, _, _, _ = self._dataset()
        for index, row in enumerate(rows, 1):
            yield RawMessage(index, *row)

    def write(self, db):
        """Write a fresh WAL SQLite mock and UTF-8 ground-truth CSV.

        A fresh temporary database gives byte-identical output on repeated runs
        in the same SQLite environment, independent of prior destination pages.
        """
        path = Path(db).resolve()
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as existing:
                tables = {row[0] for row in existing.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                is_mock = existing.execute("PRAGMA application_id").fetchone()[0] == 1212372045 or ("daily_prices" in tables and existing.execute(
                    "SELECT COUNT(*) FROM daily_prices WHERE source='mock'").fetchone()[0] > 0
                    and existing.execute("SELECT COUNT(*) FROM daily_prices WHERE source IS NULL OR source!='mock'").fetchone()[0] == 0)
                is_empty_raw = "raw_messages" in tables and existing.execute("SELECT COUNT(*) FROM raw_messages").fetchone()[0] == 0
                if not is_mock and not is_empty_raw:
                    raise ValueError("Không ghi đè cơ sở dữ liệu chưa xác định là mock. Hãy chọn đường dẫn --raw khác")
        if path.exists() and any(Path(str(path) + suffix).exists() for suffix in ("-wal", "-shm")):
            # A final read-only connection can leave empty WAL sidecars behind.
            # Let SQLite checkpoint/remove them; never unlink live WAL files.
            with closing(sqlite3.connect(path, timeout=1)) as existing:
                busy, _, _ = existing.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()
                if busy:
                    raise ValueError("Hãy đóng kết nối cơ sở dữ liệu đích trước khi sinh lại mock")
            if any(Path(str(path) + suffix).exists() for suffix in ("-wal", "-shm")):
                raise ValueError("Hãy đóng kết nối cơ sở dữ liệu đích trước khi sinh lại mock")
        rows, daily, logs, truth, master = self._dataset()
        with TemporaryDirectory(prefix="hct-mock-", dir=path.parent) as directory:
            temporary = Path(directory) / "mock.db"
            with closing(sqlite3.connect(temporary)) as conn, conn:
                conn.execute("PRAGMA journal_mode=WAL")
                conn.execute("PRAGMA application_id=1212372045")
                conn.executescript(RAW_SCHEMA)
                conn.executemany("INSERT INTO daily_ohlc VALUES (?,?,?,?,?,?,?,?)", daily)
                conn.executemany("INSERT INTO master_snapshot(recv_ts,trading_day,symbol,payload) VALUES (?,?,?,?)", master)
                conn.executemany("INSERT INTO raw_messages(recv_ts,trading_day,channel,payload) VALUES (?,?,?,?)", rows)
                conn.executemany("INSERT INTO collector_log(ts,level,event,detail) VALUES (?,?,?,?)", logs)
            temporary.replace(path)
        with path.with_name(path.stem + "_ground_truth.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["trading_day", "symbol", "side", "start_slot", "theta", "held_at_close"])
            writer.writerows(truth)
        return len(truth)


def generate_mock(db, days=DEFAULT_DAYS, seed=DEFAULT_SEED, faults=True):
    return MockSource(days, seed, faults).write(db)
