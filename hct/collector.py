"""Raw-first market collector; all external dependencies injectable for fake tests."""
from contextlib import closing
from datetime import time as dtime, timedelta
import json
import logging
from pathlib import Path
import queue
import sqlite3
import threading
import time

from hct.db import init_db
from hct.timeutil import now_vietnam, format_ts, parse_ts
from hct.sources.ssi import encode_message, plain

LOGGER = logging.getLogger(__name__)


class Clock:
    now = staticmethod(now_vietnam)
    monotonic = staticmethod(time.monotonic)

    @staticmethod
    def wait(stop, seconds):
        return stop.wait(seconds)


class StorageError(RuntimeError):
    pass


class Store:
    """One writer, unbounded FIFO, flush barriers and explicit writer failure."""
    def __init__(self, path, options, clock=None):
        self.path = Path(path)
        self.clock = clock or Clock()
        self.options = options
        if self.path.exists():
            with closing(sqlite3.connect(self.path.resolve().as_uri()+'?mode=ro', uri=True)) as conn:
                tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                if conn.execute('PRAGMA application_id').fetchone()[0] or tables.intersection({'book_events','models'}):
                    raise ValueError('Bộ thu cần DB raw real riêng; không dùng DB mô phỏng/dẫn xuất')
        init_db(path, 'raw')
        self.q = queue.Queue()
        self.failed = threading.Event()
        self.closed = False
        self.total = 0
        self.thread = threading.Thread(target=self._write, name='hct-raw-writer')
        self.thread.start()

    def check(self):
        if self.failed.is_set():
            raise StorageError('Lỗi ghi SQLite; đã dừng thu, cần kiểm tra ổ đĩa/DB')

    def enqueue(self, kind, rows):
        self.check()
        if self.closed:
            raise StorageError('Luồng ghi đã đóng')
        self.q.put((kind, rows))

    def raw(self, channel, text, received):
        self.enqueue('raw', (format_ts(received), received.date().isoformat(), channel, text))

    def log(self, event, level='INFO', detail=''):
        # Callers pass fixed messages/counts only, never repr/str(exception/SDK).
        self.enqueue('log', (format_ts(self.clock.now()), level, event, detail))
        LOGGER.log(getattr(logging, level), '%s %s', event, detail)
        if getattr(self, 'control', None):
            self.control.event(event)

    def flush(self):
        barrier = threading.Event()
        self.enqueue('barrier', barrier)
        while not barrier.wait(.05):
            self.check()
        self.check()

    def _write(self):
        try:
            with closing(sqlite3.connect(self.path, timeout=10)) as conn:
                pending = []
                last = time.monotonic()

                def commit():
                    nonlocal last
                    n_raw = 0
                    with conn:
                        for kind, row in pending:
                            if kind == 'raw':
                                conn.execute('INSERT INTO raw_messages(recv_ts,trading_day,channel,payload) VALUES(?,?,?,?)', row)
                                n_raw += 1
                            elif kind == 'log':
                                conn.execute('INSERT INTO collector_log(ts,level,event,detail) VALUES(?,?,?,?)', row)
                            else:
                                sql, values = row
                                conn.executemany(sql, values)
                    self.total += n_raw
                    pending.clear()
                    last = time.monotonic()

                while True:
                    try:
                        kind, row = self.q.get(timeout=min(.1, self.options['flush_every_seconds']))
                    except queue.Empty:
                        kind, row = 'tick', None
                    if kind in ('barrier', 'stop'):
                        commit()
                        if kind == 'stop':
                            return
                        row.set()
                    elif kind != 'tick':
                        pending.append((kind, row))
                    if len(pending) >= self.options['batch_size'] or time.monotonic()-last >= self.options['flush_every_seconds']:
                        commit()
        except Exception:
            # Never include potentially sensitive SQLite content in a traceback.
            self.failed.set()

    def close(self):
        if not self.closed:
            self.closed = True
            self.q.put(('stop', None))
            self.thread.join()
        self.check()


def ended(clock, options):
    return clock.now().time().replace(tzinfo=None) >= dtime.fromisoformat(options['stop_at'])


def in_window(clock, options):
    current = clock.now().time().replace(tzinfo=None)
    return any(dtime.fromisoformat(a) <= current <= dtime.fromisoformat(b)
               for a, b in options['windows'])


def pause(clock, stop, options, seconds):
    deadline = clock.monotonic()+seconds
    while not stop.is_set() and not ended(clock, options) and clock.monotonic()<deadline:
        clock.wait(stop, min(options['poll_seconds'], deadline-clock.monotonic()))


def renew(auth, store):
    if auth.is_token_expired:
        store.log('token_expired', 'WARNING')
        try:
            auth.refresh()
            if auth.is_token_expired:
                raise ValueError('expired')
            store.log('token_refreshed')
        except Exception:
            store.log('refresh_failed', 'WARNING')
            auth.authenticate()
            store.log('token_authenticated')


class References:
    """Independent SDK session: master retries + paced daily history once/day."""
    def __init__(self, sdk, store, options, stop, clock):
        self.sdk, self.store, self.options = sdk, store, options
        self.stop, self.clock = stop, clock
        self.error = threading.Event()
        self.next_request = 0

    def active(self):
        return not self.stop.is_set() and not ended(self.clock, self.options)

    def request(self, function, *args, **kwargs):
        delay = max(0, self.next_request-self.clock.monotonic())
        if delay:
            self.clock.wait(self.stop, delay)
        if not self.active():
            return None
        try:
            return function(*args, **kwargs)
        finally:
            self.next_request = self.clock.monotonic()+self.options['rest_min_interval_seconds']

    def _saved(self, day):
        self.store.flush()
        with closing(sqlite3.connect(self.store.path.resolve().as_uri()+'?mode=ro', uri=True)) as conn:
            n = conn.execute('SELECT COUNT(*) FROM master_snapshot WHERE trading_day=?', (day,)).fetchone()[0]
            done = conn.execute("SELECT 1 FROM collector_log WHERE event='ohlc_done' AND substr(ts,1,10)=? LIMIT 1", (day,)).fetchone()
        return n >= self.options['master_min_rows'], bool(done)

    def run(self):
        try:
            self._run()
        except StorageError:
            self.error.set()
            self.stop.set()
        except Exception:
            # Unexpected worker failures must not silently disable metadata.
            self.error.set()
            self.stop.set()

    def _run(self):
        day = self.clock.now().date().isoformat()
        master_ok, ohlc_done = self._saved(day)
        next_master = self.clock.monotonic()
        remaining = None
        retry = self.options['retry_initial_seconds']
        while self.active() and not (master_ok and ohlc_done):
            try:
                with self.sdk.Auth(self.sdk.config) as auth:
                    auth.authenticate()
                    with self.sdk.Data(auth) as data:
                        while self.active() and not (master_ok and ohlc_done):
                            renew(auth, self.store)
                            market = data.market_data
                            if not master_ok and self.clock.monotonic() >= next_master:
                                next_master = self.clock.monotonic()+self.options['master_retry_seconds']
                                try:
                                    rows = self.request(market.get_master_data)
                                    if rows is None:
                                        return
                                    # Don't mistake a stale master response for today's snapshot.
                                    valid = [plain(row) for row in rows]
                                    valid = [row for row in valid if str(row.get('trading_date','')).replace('/','-') == day]
                                    if len(valid) >= self.options['master_min_rows']:
                                        stamp = format_ts(self.clock.now())
                                        self.store.enqueue('sql', ('INSERT INTO master_snapshot(recv_ts,trading_day,symbol,payload) VALUES(?,?,?,?)',
                                            [(stamp, day, row.get('symbol'), json.dumps(row, ensure_ascii=False)) for row in valid]))
                                        self.store.flush()
                                        master_ok = True
                                        self.store.log('master_ok', detail=str(len(valid)))
                                    else:
                                        self.store.log('master_empty', 'WARNING', str(len(valid)))
                                except StorageError:
                                    raise
                                except Exception:
                                    self.store.log('master_failed', 'WARNING')
                            if not ohlc_done:
                                if remaining is None:
                                    securities = self.request(market.get_securities_info_by_board, self.sdk.Board.HOSE)
                                    if securities is None:
                                        return
                                    remaining = [row['symbol'] for item in securities if
                                                 (row := plain(item)).get('stock_type') == 'Stock' and
                                                 str(row.get('board','HOSE')) == 'HOSE']
                                    if not remaining:
                                        self.store.log('securities_empty', 'WARNING')
                                        remaining = None
                                if remaining:
                                    failed = []
                                    for symbol in remaining:
                                        if not self.active():
                                            return
                                        try:
                                            renew(auth, self.store)
                                            today = self.clock.now()
                                            bars = self.request(market.get_ohlc_1day_historical, symbol,
                                                from_date=(today-timedelta(days=self.options['ohlc_days_back'])).strftime('%Y/%m/%d 00:00:00'),
                                                to_date=today.strftime('%Y/%m/%d 23:59:59'))
                                            if bars is None:
                                                return
                                            values = [plain(bar) for bar in bars]
                                            if not values:
                                                failed.append(symbol)
                                                self.store.log('ohlc_empty', 'WARNING')
                                                continue
                                            self.store.enqueue('sql', ('INSERT OR REPLACE INTO daily_ohlc VALUES(?,?,?,?,?,?,?,?)',
                                                [(bar['trading_date'].replace('/','-'), symbol, int(bar['open_price']), int(bar['high_price']),
                                                  int(bar['low_price']), int(bar['close_price']), int(bar['volume']), float(bar['value'])) for bar in values]))
                                        except StorageError:
                                            raise
                                        except Exception:
                                            failed.append(symbol)
                                            self.store.log('ohlc_failed', 'WARNING')
                                    remaining = failed
                                    if not remaining:
                                        # FIFO flush commits history before recording daily completion.
                                        self.store.flush()
                                        self.store.log('ohlc_done')
                                        self.store.flush()
                                        ohlc_done = True
                            retry = self.options['retry_initial_seconds']
                            if not (master_ok and ohlc_done):
                                self.clock.wait(self.stop, self.options['poll_seconds'])
            except StorageError:
                raise
            except Exception:
                self.store.log('reference_session_failed', 'WARNING')
                pause(self.clock, self.stop, self.options, retry)
                retry = min(retry*2, self.options['retry_max_seconds'])
        if not master_ok:
            self.store.log('master_missing', 'WARNING', 'Thiếu master hôm nay; ngày chưa dùng được để chấm điểm')


class Collector:
    def __init__(self, sdk, store, options, *, clock=None, stop=None, ignore_hours=False):
        self.sdk, self.store, self.options = sdk, store, options
        self.clock, self.stop = clock or Clock(), stop or threading.Event()
        self.ignore_hours = ignore_hours
        self.last = self.clock.monotonic()
        self.restart = threading.Event()
        self.callback_failed = threading.Event()
        self.clock_checked = False
        self.received = 0

    def on_data(self, message):
        try:
            self.last = self.clock.monotonic()
            received = self.clock.now()
            if type(message).__name__ == 'ForeignRoomMessage':
                return
            channel, text = encode_message(message)
            self.store.raw(channel, text, received)  # Before inspection/clock diagnostics.
            self.received += 1
            if not self.clock_checked:
                body = json.loads(text)
                timestamp = body.get('trading_time') if isinstance(body, dict) else None
                if timestamp:
                    try:
                        event = parse_ts(str(timestamp).replace('/', '-'))
                        offset = (received-event).total_seconds()
                        self.clock_checked = True
                        if abs(offset) > self.options['clock_warning_seconds']:
                            self.store.log('clock_skew', 'WARNING', f'Lệch {offset:.1f}s; hãy đồng bộ giờ Windows')
                    except (ValueError, TypeError):
                        pass
        except json.JSONDecodeError:
            pass  # Raw malformed text has already been saved, unchanged.
        except Exception:
            self.callback_failed.set()

    def on_connection(self, event):
        state = plain(getattr(event, 'state', event))
        if state in ('disconnected', 'reconnecting', 'error', 'failed'):
            self.restart.set()
            self.store.log('connection_lost', 'WARNING')
        elif state in ('connected', 'reconnected'):
            self.store.log('connected')

    def run(self, *, references=True):
        worker = References(self.sdk, self.store, self.options, self.stop, self.clock)
        thread = None
        if not ended(self.clock, self.options) and references:
            thread = threading.Thread(target=worker.run, name='hct-reference')
            thread.start()
        retry = self.options['retry_initial_seconds']
        try:
            while not self.stop.is_set() and not ended(self.clock, self.options):
                try:
                    with self.sdk.Auth(self.sdk.config) as auth:
                        auth.authenticate()
                        self.store.log('auth_ok')
                        while not self.stop.is_set() and not ended(self.clock, self.options):
                            renew(auth, self.store)
                            self.restart.clear()
                            self.last = self.clock.monotonic()
                            with self.sdk.Stream(auth) as stream:
                                ws = stream.streaming
                                ws.on_data, ws.on_connection = self.on_data, self.on_connection
                                ws.connect()
                                ws.subscribe_board([self.sdk.Board.HOSE])
                                ws.subscribe_session_flag()
                                self.store.log('subscribed', detail='HOSE')
                                mark = self.clock.monotonic()
                                while not self.stop.is_set() and not ended(self.clock, self.options):
                                    self.store.check()
                                    if self.callback_failed.is_set():
                                        raise StorageError('Không lưu được tin SDK; đã dừng thu')
                                    ws.wait(timeout_ms=int(self.options['poll_seconds']*1000))
                                    self.store.check()
                                    if self.callback_failed.is_set():
                                        raise StorageError('Không lưu được tin SDK; đã dừng thu')
                                    if self.restart.is_set() or auth.is_token_expired:
                                        break
                                    if self.clock.monotonic()-self.last > self.options['silence_limit_seconds'] and (self.ignore_hours or in_window(self.clock, self.options)):
                                        self.store.log('silent', 'WARNING')
                                        break
                                    if self.clock.monotonic()-mark >= self.options['rate_log_seconds']:
                                        self.store.log('rate', detail=str(self.received))
                                        mark = self.clock.monotonic()
                            if not self.stop.is_set() and not ended(self.clock, self.options):
                                pause(self.clock, self.stop, self.options, retry)
                                retry = min(retry*2, self.options['retry_max_seconds'])
                except StorageError:
                    raise
                except Exception:
                    self.store.log('session_failed', 'WARNING')
                    pause(self.clock, self.stop, self.options, retry)
                    retry = min(retry*2, self.options['retry_max_seconds'])
            if worker.error.is_set():
                raise StorageError('Luồng metadata bị lỗi; đã dừng thu')
            self.store.log('end_of_day' if ended(self.clock, self.options) else 'stopped')
        except KeyboardInterrupt:
            self.store.log('stopped_by_user')
        finally:
            self.stop.set()
            if thread is not None:
                thread.join()
            self.store.close()


def collect(path, config, *, env_path='.env', ignore_hours=False, control=None):
    from hct.sources.ssi import from_environment
    options = config['collector']
    if options['board'] != 'HOSE':
        raise ValueError('Bộ thu chỉ hỗ trợ board HOSE theo đặc tả')
    for key in ('poll_seconds','batch_size','flush_every_seconds','rest_min_interval_seconds',
                'master_retry_seconds','master_min_rows','retry_initial_seconds','retry_max_seconds'):
        if options[key] <= 0:
            raise ValueError('Cấu hình thời gian/kích thước bộ thu phải dương')
    sdk = from_environment(env_path)
    store = Store(path, options)
    store.control = control
    stop = threading.Event()
    watcher = threading.Thread(target=control.watch,args=(stop,),daemon=True) if control else None
    if watcher:
        watcher.start()
    try:
        Collector(sdk, store, options, stop=stop, ignore_hours=ignore_hours).run()
    finally:
        stop.set()
        if watcher:
            watcher.join(timeout=1)
