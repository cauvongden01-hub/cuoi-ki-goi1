"""Incremental SQLite tailer; no network, credentials or intraday model fitting."""
from collections import defaultdict
from contextlib import closing
from datetime import datetime
import hashlib
import json
import logging
from pathlib import Path
import sqlite3
import time

from hct.config import load_config
from hct.db import init_db
from hct.data.clean import MessageCleaner, load_context, normalize_day, _integer
from hct.data.events import event_timestamp
from hct.data.provenance import raw_source
from hct.data.quality import CleaningQuality, OWNED_METRICS
from hct.sources.base import BookEvent, RawMessage, Skip
from hct.finance.grid import minute_slots, gap_flags, grid_for_symbol
from hct.analytics.pipeline import compute_scores
from hct.timeutil import now_vietnam, format_ts, parse_ts

LIVE_SCHEMA = """
CREATE TABLE IF NOT EXISTS live_checkpoint(
 id INTEGER PRIMARY KEY CHECK(id=1), raw_path TEXT NOT NULL, raw_identity TEXT NOT NULL,
 last_id INTEGER NOT NULL, trading_date TEXT NOT NULL, model_json TEXT NOT NULL,
 context_hash TEXT NOT NULL, updated_at TEXT NOT NULL, latest_event_ts TEXT);
CREATE TABLE IF NOT EXISTS live_event_times(
 raw_id INTEGER PRIMARY KEY, trading_date TEXT NOT NULL, event_ts TEXT NOT NULL, offset_seconds REAL);
CREATE INDEX IF NOT EXISTS ix_live_times ON live_event_times(trading_date,event_ts);
"""
SCORE_COLUMNS = ("trading_date", "symbol", "slot", "side", "status", "q", "r", "t", "d",
                 "f_r", "f_t", "f_d", "s", "band", "delta_s", "alert")


def enable_console_logging():
    """Only this worker's safe counters, independent of the root logger level."""
    logger=logging.getLogger(__name__)
    if not any(getattr(handler,'hct_live_console',False) for handler in logger.handlers):
        handler=logging.StreamHandler()
        handler.hct_live_console=True
        handler.setFormatter(logging.Formatter('%(message)s'))
        logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate=False


def _event(row):
    return BookEvent(row['raw_id'], row['symbol'], row['trading_date'], row['event_ts'], row['recv_ts'],
                     row['ceiling'], row['floor'], row['ref'],
                     tuple((row[f'bid{k}_p'],row[f'bid{k}_v']) for k in range(1,4)),
                     tuple((row[f'ask{k}_p'],row[f'ask{k}_v']) for k in range(1,4)))


def _model(conn, day, source, cfg):
    for row in conn.execute('SELECT * FROM models ORDER BY created_at DESC,model_id DESC'):
        stored, params = json.loads(row['config_json']), json.loads(row['params_json'])
        train = json.loads(row['train_days'])
        if not train or max(train) >= day or train != params['train_days'] or stored.get('source') != source:
            continue
        if any(stored[key] != cfg[key] for key in ('grid','features','model','label','cleaning')):
            raise ValueError('Cấu hình live khác mô hình đã huấn luyện; không tự thay tham số')
        return {'model_id':row['model_id'], 'config':stored, 'params':params}
    raise ValueError('Cần mô hình cùng nguồn, huấn luyện từ các ngày trước; live không tự fit')


def _cycle(raw, db, cfg, now):
    day = now.date().isoformat()
    source = raw_source(raw)
    identity = f'{raw.stat().st_dev}:{raw.stat().st_ino}:{source}'
    with closing(sqlite3.connect(raw.as_uri()+'?mode=ro',uri=True,timeout=0)) as reader, closing(sqlite3.connect(db,timeout=0)) as writer:
        reader.row_factory = writer.row_factory = sqlite3.Row
        reader.execute('PRAGMA query_only=ON')
        reader.execute('BEGIN')
        # The transaction pins context, raw upper bound and incremental tail together.
        maximum = reader.execute('SELECT COALESCE(MAX(id),0) FROM raw_messages').fetchone()[0]
        ctx = load_context(reader)
        history = [dict(row) for row in reader.execute('SELECT * FROM daily_ohlc ORDER BY trading_date,symbol')]
        context = {'universe':sorted(ctx.universe),
                   'master':[(symbol,value) for (date,symbol),value in sorted(ctx.master.items()) if date==day],
                   'history':[row for row in history if normalize_day(row['trading_date']) < day]}
        context_hash = hashlib.sha256(json.dumps(context,sort_keys=True).encode('utf-8')).hexdigest()
        if not ctx.universe or not context['master']:
            raise ValueError('Chưa có universe/master của hôm nay; chưa tiến checkpoint')
        writer.executescript(LIVE_SCHEMA)
        with writer:
            writer.execute('BEGIN IMMEDIATE')
            state = writer.execute('SELECT * FROM live_checkpoint WHERE id=1').fetchone()
            if state and (state['raw_path']!=str(raw) or state['raw_identity']!=identity or maximum<state['last_id']):
                raise ValueError('Raw đã bị thay thế/cắt ngắn hoặc đổi đường dẫn; không tiếp tục checkpoint cũ')
            same_day = state is not None and state['trading_date']==day
            if same_day:
                if state['context_hash']!=context_hash:
                    raise ValueError('Master/universe/lịch sử trước phiên thay đổi; cần đối chiếu offline trước khi tiếp tục')
                model = json.loads(state['model_json'])
                if any(model['config'][key]!=cfg[key] for key in ('grid','features','model','label','cleaning')):
                    raise ValueError('Cấu hình khác snapshot model của phiên; chưa tiến checkpoint')
            else:
                if writer.execute('SELECT 1 FROM book_events WHERE trading_date=? LIMIT 1',(day,)).fetchone():
                    raise ValueError('Đã có dữ liệu hôm nay nhưng chưa có checkpoint live; dùng DB mô hình các ngày trước')
                model = _model(writer,day,source,cfg)
            last = state['last_id'] if state else 0
            if reader.execute("SELECT 1 FROM raw_messages WHERE id>? AND id<=? AND replace(trading_day,'/','-')>? LIMIT 1",(last,maximum,day)).fetchone():
                raise ValueError('Raw có ngày tương lai; chưa tiến checkpoint, cần kiểm tra ngày máy thu')
            adapter = MessageCleaner(reject_out_of_order=cfg['cleaning']['reject_out_of_order'])
            for row in writer.execute('SELECT * FROM book_events WHERE trading_date=? ORDER BY raw_id',(day,)):
                adapter.previous[(row['symbol'],day)] = _event(row)
            quality = CleaningQuality()
            count = 0
            # No payload at or below the committed watermark is read from raw.
            for row in reader.execute("SELECT * FROM raw_messages WHERE id>? AND id<=? AND trading_day IN (?,?) ORDER BY id",(last,maximum,day,day.replace('-','/'))):
                if normalize_day(row['trading_day'])!=day:
                    continue
                count += 1
                if count % 10000 == 0:
                    logging.getLogger(__name__).info('  Đã đọc %s tin mới của %s...',count,day)
                message = RawMessage(**dict(row))
                stamp = event_timestamp(message.payload)
                offset = None
                if stamp is not None:
                    try:
                        offset = (parse_ts(message.recv_ts)-parse_ts(stamp)).total_seconds()
                        quality.record_offset(day,offset)
                    except (ValueError,TypeError):
                        pass
                    writer.execute('INSERT INTO live_event_times VALUES (?,?,?,?)',(message.id,day,stamp,offset))
                result = adapter.to_book_event(message,ctx)
                if isinstance(result,BookEvent):
                    writer.execute('INSERT INTO book_events VALUES ('+','.join('?' for _ in range(20))+')',result.db_values())
                    quality.record(day,'accepted',result)
                elif isinstance(result,Skip):
                    quality.record(day,'skipped:'+result.reason)
                else:
                    quality.record(day,'rejected:'+result.reason)
                    writer.execute('INSERT INTO rejected_messages VALUES (?,?,?)',(message.id,result.reason,result.detail))
            for symbol in sorted(ctx.universe):
                writer.execute("INSERT OR IGNORE INTO securities VALUES (?, 'HOSE', NULL)",(symbol,))
            for (date,symbol),item in ctx.master.items():
                if date==day:
                    writer.execute('INSERT OR REPLACE INTO reference_prices VALUES (?,?,?,?,?)',
                                   (date,symbol,*(_integer(item.get(k)) for k in ('ceiling','floor','ref_price'))))
            for row in history:
                date=normalize_day(row['trading_date'])
                if date<=day:
                    writer.execute('INSERT OR REPLACE INTO daily_volume VALUES (?,?,?,?,?)',
                                   (date,row['symbol'].upper(),row['volume'],row['close'],source))
            existing = dict(writer.execute('SELECT metric,value FROM data_quality WHERE trading_date=?',(day,)).fetchall())
            logging.getLogger(__name__).info('  Làm sạch xong %s tin mới; cập nhật lưới/điểm với model đã chốt...',count)
            for metric in OWNED_METRICS:
                if metric in ('clock_offset_median','symbols_seen'):
                    continue
                value = (existing.get(metric) or 0)+quality.days[day][metric]
                writer.execute('INSERT OR REPLACE INTO data_quality VALUES (?,?,?)',(day,metric,value))
            size=writer.execute('SELECT COUNT(*) FROM live_event_times WHERE trading_date=? AND offset_seconds IS NOT NULL',(day,)).fetchone()[0]
            offsets=[row[0] for row in writer.execute('SELECT offset_seconds FROM live_event_times WHERE trading_date=? AND offset_seconds IS NOT NULL ORDER BY offset_seconds LIMIT ? OFFSET ?',
                                                     (day,2 if size%2==0 else 1,max(0,(size-1)//2)))]
            median = sum(offsets)/len(offsets) if offsets else None
            symbols = writer.execute('SELECT COUNT(DISTINCT symbol) FROM book_events WHERE trading_date=?',(day,)).fetchone()[0]
            times = [row[0] for row in writer.execute('SELECT event_ts FROM live_event_times WHERE trading_date=? AND substr(event_ts,1,10)=?',(day,day))]
            slots = [slot for slot in minute_slots(cfg['grid']['sessions']) if slot<=now.strftime('%H:%M')]
            gaps = gap_flags(day,times,slots,cfg['grid']['gap_silence_seconds'],cfg['grid']['sessions'])
            events=defaultdict(list)
            for row in writer.execute('SELECT * FROM book_events WHERE trading_date=? ORDER BY symbol,event_ts,raw_id',(day,)):
                events[row['symbol']].append(dict(row))
            writer.execute('DELETE FROM grid_states WHERE trading_date=?',(day,))
            grid=[]
            for symbol,book in sorted(events.items()):
                grid.extend({'trading_date':day,'symbol':symbol,**row} for row in grid_for_symbol(book,day,(),slots=slots,gaps=gaps))
            writer.executemany('INSERT INTO grid_states VALUES (?,?,?,?,?,?,?,?,?,?,?,?)',
                               [(r['trading_date'],r['symbol'],r['slot'],r['state'],r['q'],r['gap'],
                                 *(r[f'{side}{k}_v'] for side in ('bid','ask') for k in range(1,4))) for r in grid])
            daily=[dict(row) for row in writer.execute('SELECT * FROM daily_volume ORDER BY trading_date,symbol')]
            scores,_,_,missing=compute_scores(grid,daily,model['config'],frozen=model['params'])
            writer.execute('DELETE FROM scores WHERE trading_date=?',(day,))
            writer.executemany('INSERT INTO scores VALUES ('+','.join('?' for _ in range(17))+')',
                               [tuple(row[k] for k in SCORE_COLUMNS)+(model['model_id'],) for row in scores])
            writer.executemany('INSERT OR REPLACE INTO data_quality VALUES (?,?,?)',
                               [(day,'clock_offset_median',median),(day,'symbols_seen',symbols),(day,'source_mock',int(source=='mock')),
                                (day,'gap_slots',sum(gaps)),(day,'symbols_no_history',len(missing[day]))])
            latest = max(times) if times else None
            writer.execute('INSERT OR REPLACE INTO live_checkpoint VALUES (1,?,?,?,?,?,?,?,?)',
                           (str(raw),identity,maximum,day,json.dumps(model,sort_keys=True),context_hash,format_ts(now),latest))
            return {'trading_date':day,'new_messages':count,'last_id':maximum,'n_scores':len(scores),
                    'model_id':model['model_id'],'updated_at':format_ts(now),'latest_event_ts':latest}


def cycle(raw, db, config=None, *, now=None, attempts=5, sleep=time.sleep):
    raw, db = Path(raw).resolve(),Path(db).resolve()
    if raw==db or (raw.exists() and db.exists() and raw.samefile(db)):
        raise ValueError('Raw và DB dẫn xuất phải khác nhau')
    cfg=load_config() if config is None else config
    if attempts<1:
        raise ValueError('Số lần thử lại phải lớn hơn 0')
    for attempt in range(attempts):
        try:
            # init_db only targets derived storage; never opens raw for writing.
            init_db(db)
            return _cycle(raw,db,cfg,now or now_vietnam())
        except sqlite3.OperationalError as error:
            if not any(word in str(error).lower() for word in ('locked','busy')) or attempt+1==attempts:
                raise
            logging.getLogger(__name__).warning('  SQLite đang bận; thử lại lần %s/%s, checkpoint chưa đổi',attempt+2,attempts)
            sleep(min(.2*2**attempt,2))


def run_live(raw, db, every=30, config=None, *, clock=now_vietnam, sleep=time.sleep,
             stop_file=None, wait_for_data=False):
    if every<=0:
        raise ValueError('Chu kỳ live phải lớn hơn 0 giây')
    while True:
        if stop_file and Path(stop_file).exists(): return
        now=clock()
        stop=now.replace(hour=15,minute=0,second=0,microsecond=0)
        if now>=stop:
            logging.getLogger(__name__).info('Đã đến 15:00 giờ Việt Nam; dừng live.')
            return
        tick_started=time.monotonic()
        try:
            logging.getLogger(__name__).info('[%s] Bắt đầu chu kỳ live; đọc ID mới từ SQLite chỉ đọc...',now.strftime('%H:%M:%S'))
            if wait_for_data and not Path(raw).exists():
                raise FileNotFoundError()
            result=cycle(raw,db,config,now=now,sleep=sleep)
            if result is not None:
                logging.getLogger(__name__).info('  Đã cập nhật %s | tin mới=%s | dòng điểm=%s | ID=%s | tin sàn=%s',
                    result['updated_at'],result['new_messages'],result['n_scores'],result['last_id'],result['latest_event_ts'] or 'chưa có')
        except sqlite3.OperationalError as error:
            if not any(word in str(error).lower() for word in ('locked','busy')) and not (wait_for_data and 'no such table' in str(error).lower()):
                raise
            logging.getLogger(__name__).warning('DB đang bận; sẽ thử lại, checkpoint chưa đổi')
        except (ValueError,FileNotFoundError) as error:
            if not wait_for_data or not (isinstance(error,FileNotFoundError) or str(error).startswith('Chưa có universe/master')):
                raise
            logging.getLogger(__name__).info('Đang chờ dữ liệu/master của phiên; chưa tiến checkpoint.')
        remaining=(stop-clock()).total_seconds()
        if remaining<=0:
            logging.getLogger(__name__).info('Đã đến 15:00 giờ Việt Nam; dừng live.')
            return
        delay=max(0,every-(time.monotonic()-tick_started))
        logging.getLogger(__name__).info('  Chờ %.1f giây tới chu kỳ tiếp theo. Ctrl+C để dừng.',min(delay,remaining))
        if stop_file:
            deadline=time.monotonic()+min(delay,remaining)
            while time.monotonic()<deadline:
                if Path(stop_file).exists(): return
                sleep(min(.2,max(0,deadline-time.monotonic())))
        else:
            sleep(min(delay,remaining))
