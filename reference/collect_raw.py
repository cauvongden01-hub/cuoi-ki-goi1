"""
collect_raw.py - Thu tin nhan streaming SSI FastConnect Data vao SQLite (chi ghi nguyen van).

CHUAN BI (lam mot lan)
  1. pip install ssi-fc-data
  2. Tao file .env canh file nay, noi dung 2 dong (KHONG chia se file nay, KHONG dua len git):
         SSI_CONSUMER_ID=...
         SSI_CONSUMER_SECRET=...

CACH CHAY
  python collect_raw.py --show 20          # chay thu: in 20 tin nhan dau ra man hinh
  python collect_raw.py                    # chay ca phien, tu dung sau 15:00 (gio Viet Nam)
  python collect_raw.py --channel X:ALL --db data/raw.db

Khong dat lenh. Chi doc du lieu thi truong.
"""
import argparse
import json
import os
import queue
import sqlite3
import sys
import threading
import time
from datetime import datetime, time as dtime, timedelta, timezone

try:
    from zoneinfo import ZoneInfo
    TZ = ZoneInfo("Asia/Ho_Chi_Minh")
except Exception:          # Windows thieu tzdata: Viet Nam khong co gio mua he => UTC+7 co dinh
    TZ = timezone(timedelta(hours=7), "ICT")
URL = "https://fc-data.ssi.com.vn/"
STREAM_URL = "https://fc-datahub.ssi.com.vn/"

STOP_AT = dtime(15, 0)                       # tu dung sau gio nay
TRADING_WINDOWS = [(dtime(9, 0), dtime(11, 30)), (dtime(13, 0), dtime(14, 45))]
SILENCE_LIMIT = 90                           # giay khong co tin nhan trong gio giao dich -> noi lai
BATCH_SIZE = 500
FLUSH_EVERY = 2.0                            # giay


def now_vn():
    return datetime.now(TZ)


def ts_str(dt=None):
    return (dt or now_vn()).strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]


def load_env(path=".env"):
    """Doc file .env don gian (KEY=VALUE), khong can thu vien ngoai."""
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


class Config:
    """Doi tuong cau hinh ma thu vien SSI mong doi (giong config.py cua ho)."""
    auth_type = "Bearer"
    url = URL
    stream_url = STREAM_URL

    def __init__(self, consumer_id, consumer_secret):
        self.consumerID = consumer_id
        self.consumerSecret = consumer_secret


def in_trading_window(dt):
    t = dt.timetz().replace(tzinfo=None)
    return any(a <= t <= b for a, b in TRADING_WINDOWS)


class Store:
    """SQLite: raw_messages (nguyen van) va collector_log (nhat ky). Ghi theo lo trong luong rieng."""

    def __init__(self, db_path):
        os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
        self.db_path = db_path
        con = sqlite3.connect(db_path)
        con.execute("PRAGMA journal_mode=WAL")
        con.execute("""CREATE TABLE IF NOT EXISTS raw_messages(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            recv_ts TEXT NOT NULL, trading_day TEXT NOT NULL,
            channel TEXT, payload TEXT NOT NULL)""")
        con.execute("""CREATE TABLE IF NOT EXISTS collector_log(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL, level TEXT, event TEXT, detail TEXT)""")
        con.execute("CREATE INDEX IF NOT EXISTS ix_raw_day ON raw_messages(trading_day, recv_ts)")
        con.commit()
        con.close()
        self.q = queue.Queue()
        self.stop_flag = threading.Event()
        self.total = 0
        self.thread = threading.Thread(target=self._writer, daemon=True)
        self.thread.start()

    def put_message(self, channel, payload_text):
        dt = now_vn()
        self.q.put(("raw", (ts_str(dt), dt.strftime("%Y-%m-%d"), channel, payload_text)))

    def log(self, level, event, detail=""):
        self.q.put(("log", (ts_str(), level, event, str(detail)[:2000])))
        print(f"[{ts_str()}] {level} {event} {detail}", flush=True)

    def _writer(self):
        con = sqlite3.connect(self.db_path)
        raws, logs, last = [], [], time.time()
        while True:
            try:
                kind, row = self.q.get(timeout=0.5)
                (raws if kind == "raw" else logs).append(row)
            except queue.Empty:
                pass
            due = time.time() - last >= FLUSH_EVERY or len(raws) >= BATCH_SIZE
            finished = self.stop_flag.is_set() and self.q.empty()
            if (due or finished) and (raws or logs):
                if raws:
                    con.executemany("INSERT INTO raw_messages(recv_ts,trading_day,channel,payload) VALUES(?,?,?,?)", raws)
                    self.total += len(raws)
                if logs:
                    con.executemany("INSERT INTO collector_log(ts,level,event,detail) VALUES(?,?,?,?)", logs)
                con.commit()
                raws, logs, last = [], [], time.time()
            if finished:
                con.close()
                return

    def close(self):
        self.stop_flag.set()
        self.thread.join(timeout=15)


class Collector:
    def __init__(self, cfg, store, channel, stream_factory, show=0, ignore_hours=False):
        self.cfg, self.store, self.channel = cfg, store, channel
        self.stream_factory = stream_factory
        self.show, self.shown = show, 0
        self.ignore_hours = ignore_hours
        self.last_msg = time.time()
        self.need_restart = threading.Event()
        self.count_minute = 0

    # --- cac ham goi lai tu thu vien SSI (chay trong luong cua thu vien: phai that nhanh) ---
    def on_message(self, msg):
        self.last_msg = time.time()
        self.count_minute += 1
        try:
            text = msg if isinstance(msg, str) else json.dumps(msg, ensure_ascii=False)
            ch = msg.get("DataType") if isinstance(msg, dict) else None
        except Exception as e:  # khong bao gio de loi lam dung luong nhan
            text, ch = repr(msg), None
            self.store.log("WARN", "serialize_fail", e)
        self.store.put_message(ch, text)
        if self.shown < self.show:
            self.shown += 1
            print(f"--- tin nhan {self.shown} ---\n{text[:1500]}", flush=True)

    def on_error(self, err):
        self.store.log("ERROR", "stream_error", err)
        self.need_restart.set()

    def on_close(self):
        self.store.log("WARN", "stream_closed")
        self.need_restart.set()

    # --- vong chinh ---
    def run(self):
        backoff = 2
        while True:
            dt = now_vn()
            if not self.ignore_hours and dt.timetz().replace(tzinfo=None) >= STOP_AT:
                self.store.log("INFO", "end_of_day")
                return
            self.need_restart.clear()
            self.last_msg = time.time()
            try:
                # Tao client moi moi lan noi => tu xin accessToken moi neu token cu het han
                self.stream_factory(self)
                self.store.log("INFO", "connected", f"channel={self.channel}")
                backoff = 2
            except Exception as e:
                self.store.log("ERROR", "connect_fail", e)
                time.sleep(backoff)
                backoff = min(backoff * 2, 60)
                continue
            self._watch()
            time.sleep(backoff)
            backoff = min(backoff * 2, 60)

    def _watch(self):
        """Cho cho den khi ket noi hong, im lang qua lau, hoac het gio."""
        minute_mark = time.time()
        while True:
            time.sleep(1)
            dt = now_vn()
            if not self.ignore_hours and dt.timetz().replace(tzinfo=None) >= STOP_AT:
                return
            if self.need_restart.is_set():
                self.store.log("WARN", "restart", "error_or_close")
                return
            silent = time.time() - self.last_msg
            if silent > SILENCE_LIMIT and (self.ignore_hours or in_trading_window(dt)):
                self.store.log("WARN", "restart", f"silent_{int(silent)}s")
                return
            if time.time() - minute_mark >= 60:
                self.store.log("INFO", "rate", f"{self.count_minute} tin/phut, tong da ghi {self.store.total}")
                self.count_minute, minute_mark = 0, time.time()


def real_stream_factory(collector):
    """Noi that vao SSI bang thu vien ssi-fc-data."""
    try:
        from ssi_fc_data.fc_md_stream import MarketDataStream
        from ssi_fc_data.fc_md_client import MarketDataClient
    except ImportError:
        sys.exit("Chua cai thu vien. Chay: pip install ssi-fc-data")
    old = getattr(collector, "stream", None)
    if old is not None:  # dong ket noi cu (neu co) de khong ro ri luong
        try:
            old.connection.close()
        except Exception:
            pass
    cfg = collector.cfg
    stream = MarketDataStream(cfg, MarketDataClient(cfg), on_close=collector.on_close)
    stream.start(collector.on_message, collector.on_error, collector.channel)
    collector.stream = stream  # giu tham chieu de khong bi huy


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--channel", default="X:ALL")
    ap.add_argument("--db", default="data/raw.db")
    ap.add_argument("--show", type=int, default=0, help="in N tin nhan dau ra man hinh")
    ap.add_argument("--ignore-hours", action="store_true", help="chay thu ngoai gio giao dich (khong tu dung 15:00)")
    args = ap.parse_args()

    load_env()
    cid, sec = os.environ.get("SSI_CONSUMER_ID"), os.environ.get("SSI_CONSUMER_SECRET")
    if not cid or not sec:
        sys.exit("Thieu SSI_CONSUMER_ID / SSI_CONSUMER_SECRET trong file .env")

    store = Store(args.db)
    store.log("INFO", "start", f"channel={args.channel} db={args.db}")
    col = Collector(Config(cid, sec), store, args.channel, real_stream_factory,
                    show=args.show, ignore_hours=args.ignore_hours)
    try:
        col.run()
    except KeyboardInterrupt:
        store.log("INFO", "stopped_by_user")
    finally:
        store.close()
        print(f"Da ghi {store.total} tin nhan vao {args.db}")


if __name__ == "__main__":
    main()
