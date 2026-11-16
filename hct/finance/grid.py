"""Minute LOCF grids with market-wide raw-message silence detection."""
from bisect import bisect_right
from collections import defaultdict
from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path
import sqlite3

from hct.config import load_config
from hct.timeutil import parse_ts
from .book import book_state

DEFAULT_SESSIONS = (("09:15", "11:30"), ("13:00", "14:30"))


def minute_slots(sessions=DEFAULT_SESSIONS):
    """Include both endpoints and omit lunch; require disjoint ordered sessions."""
    slots = []
    for start, end in sessions:
        current = datetime.strptime(start, "%H:%M")
        stop = datetime.strptime(end, "%H:%M")
        if stop < current or (slots and start <= slots[-1]):
            raise ValueError("Các phiên phải tăng dần và không chồng lấn")
        while current <= stop:
            slots.append(current.strftime("%H:%M"))
            current += timedelta(minutes=1)
    return slots


def gap_flags(day, receive_times, slots, silence_seconds=90):
    """Count all raw messages in (t - silence_seconds, t], even rejected ones."""
    if silence_seconds <= 0:
        raise ValueError("Khoảng im lặng phải lớn hơn 0")
    times = sorted(parse_ts(value) if isinstance(value, str) else value for value in receive_times)
    flags = []
    for slot in slots:
        timestamp = parse_ts(f"{day} {slot}:00.000")
        lower = timestamp - timedelta(seconds=silence_seconds)
        # TODO(decision): prose says >90s, but spec 02 section 5 explicitly
        # defines (t-90s,t]. Follow that interval (and reference): exactly 90s
        # old is outside the window, pending clarification of the prose.
        flags.append(int(bisect_right(times, timestamp) == bisect_right(times, lower)))
    return flags


def grid_for_symbol(events, day, receive_times, *, sessions=DEFAULT_SESSIONS, silence_seconds=90,
                    slots=None, gaps=None):
    """Events are canonical DB mappings. recv_ts/raw_id resolve same-time ties.

    No event from after the slot is visible. No prior-day state is carried in.
    Gap flags do not overwrite LOCF state, so features can mark a whole streak.
    """
    slots = minute_slots(sessions) if slots is None else slots
    gaps = gap_flags(day, receive_times, slots, silence_seconds) if gaps is None else gaps
    if len(slots) != len(gaps):
        raise ValueError("Số mốc và số cờ gap phải bằng nhau")
    ordered = sorted((event for event in events if event["trading_date"] == day),
                     key=lambda event: (event["recv_ts"], event["raw_id"]))
    times = [parse_ts(event["recv_ts"]) for event in ordered]
    result, index = [], -1
    for slot, gap in zip(slots, gaps):
        timestamp = parse_ts(f"{day} {slot}:00.000")
        while index + 1 < len(ordered) and times[index + 1] <= timestamp:
            index += 1
        event = ordered[index] if index >= 0 else None
        if event is None:
            state, quantity = "NONE", None
            volumes = {f"{side}{level}_v": None for side in ("bid", "ask") for level in range(1, 4)}
        else:
            bids, asks = [[(event[f"{side}{level}_p"], event[f"{side}{level}_v"])
                           for level in range(1, 4)] for side in ("bid", "ask")]
            state, quantity = book_state(event["ceiling"], event["floor"], bids, asks)
            volumes = {f"{side}{level}_v": event[f"{side}{level}_v"]
                       for side in ("bid", "ask") for level in range(1, 4)}
        result.append({"slot": slot, "state": state, "q": quantity, "gap": gap, **volumes})
    return result


def build_grid(db, raw=None, config=None):
    """Transactionally rebuild grid_states and gap_slots, preserving raw data.

    gap_slots counts market-wide missing minute marks once per day, not once
    per symbol. The raw path is required unless paths.raw_db is in config.
    """
    cfg = load_config() if config is None else config
    raw = Path(raw if raw is not None else cfg["paths"]["raw_db"]).resolve()
    db = Path(db).resolve()
    if raw == db or (raw.exists() and db.exists() and raw.samefile(db)):
        raise ValueError("Tệp dữ liệu thô và tệp dẫn xuất phải khác nhau")
    grid_config = cfg.get("grid", {})
    slots = minute_slots(grid_config.get("sessions", DEFAULT_SESSIONS))
    silence = grid_config.get("gap_silence_seconds", 90)
    with closing(sqlite3.connect(raw.as_uri() + "?mode=ro", uri=True)) as reader:
        receive_times = defaultdict(list)
        for (stamp,) in reader.execute("SELECT recv_ts FROM raw_messages ORDER BY recv_ts,id"):
            day = parse_ts(stamp).date().isoformat()
            receive_times[day].append(stamp)
    # Do not create a new empty derived database if the caller gave a wrong path.
    with closing(sqlite3.connect(db.as_uri() + "?mode=rw", uri=True)) as writer, writer:
        writer.row_factory = sqlite3.Row
        events = defaultdict(list)
        for row in writer.execute("SELECT * FROM book_events ORDER BY trading_date,symbol,recv_ts,raw_id"):
            events[(row["trading_date"], row["symbol"])].append(dict(row))
        gaps_by_day = {day: gap_flags(day, times, slots, silence) for day, times in receive_times.items()}
        writer.execute("DELETE FROM grid_states")
        writer.execute("DELETE FROM data_quality WHERE metric='gap_slots'")
        count = 0
        for (day, symbol), book_events in sorted(events.items()):
            if day not in gaps_by_day:
                raise ValueError("Thiếu tin raw của ngày đã làm sạch")
            states = grid_for_symbol(book_events, day, (), slots=slots, gaps=gaps_by_day[day])
            writer.executemany("INSERT INTO grid_states VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                               [(day, symbol, row["slot"], row["state"], row["q"], row["gap"],
                                 *(row[f"{side}{level}_v"] for side in ("bid", "ask") for level in range(1, 4)))
                                for row in states])
            count += len(states)
        writer.executemany("INSERT INTO data_quality VALUES (?, 'gap_slots', ?)",
                           [(day, sum(flags)) for day, flags in sorted(gaps_by_day.items())])
    return count
