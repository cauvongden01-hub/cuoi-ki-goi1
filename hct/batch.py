"""Rebuild the unified dashboard DB using a frozen, already evaluated model."""
from contextlib import closing
from copy import deepcopy
import json
from pathlib import Path
import sqlite3
import tempfile
import time

from hct.db import RAW_SCHEMA, init_db
from hct.data.provenance import raw_source
from hct.data.clean import clean
from hct.finance.grid import build_grid
from hct.analytics.pipeline import score_database

TABLES = ('securities','reference_prices','daily_volume','book_events','rejected_messages',
          'grid_states','scores','models','observations','eval_results','data_quality')


def snapshot(raw, target, days):
    with closing(sqlite3.connect(Path(raw).resolve().as_uri()+'?mode=ro',uri=True)) as reader, closing(sqlite3.connect(target)) as writer:
        reader.execute('PRAGMA query_only=ON')
        reader.execute('BEGIN')
        writer.executescript(RAW_SCHEMA)
        marker=int(reader.execute('PRAGMA application_id').fetchone()[0])
        writer.execute(f'PRAGMA application_id={marker}')
        args=days+[day.replace('-','/') for day in days]
        marks=','.join('?' for _ in args)
        queries=[('raw_messages',f'SELECT * FROM raw_messages WHERE trading_day IN ({marks}) ORDER BY id',args,5),
                 ('master_snapshot',f'SELECT * FROM master_snapshot WHERE trading_day IN ({marks}) ORDER BY id',args,5),
                 ('daily_ohlc',"SELECT * FROM daily_ohlc WHERE replace(trading_date,'/','-')<=? ORDER BY trading_date,symbol",[max(days)],8)]
        counts={}
        with writer:
            for table,sql,parameters,width in queries:
                cursor=reader.execute(sql,parameters)
                counts[table]=0
                while rows:=cursor.fetchmany(10000):
                    writer.executemany(f'INSERT INTO {table} VALUES('+','.join('?' for _ in range(width))+')',rows)
                    counts[table]+=len(rows)
        reader.rollback()
        actual={row[0].replace('/','-') for row in writer.execute('SELECT DISTINCT trading_day FROM raw_messages')}
        if actual!=set(days):
            raise ValueError('Raw thiếu phiên yêu cầu; giữ nguyên DB đang dùng')
    return counts


def publish(prepared, target, backup):
    """Transactional replace works with read-only dashboard readers in WAL mode."""
    target=Path(target)
    if target.exists():
        with closing(sqlite3.connect(target.resolve().as_uri()+'?mode=ro',uri=True)) as old, closing(sqlite3.connect(backup)) as copy:
            old.backup(copy)
    init_db(target)
    with closing(sqlite3.connect(target.resolve().as_uri(),uri=True,timeout=30)) as writer:
        writer.execute('ATTACH DATABASE ? AS prepared',(Path(prepared).resolve().as_uri()+'?mode=ro',))
        with writer:
            for table in TABLES:
                writer.execute(f'DELETE FROM {table}')
                writer.execute(f'INSERT INTO {table} SELECT * FROM prepared.{table}')
            tables={row[0] for row in writer.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            for table in ('live_checkpoint','live_event_times'):
                if table in tables:
                    writer.execute(f'DELETE FROM {table}')


def build_batch(raw, db, frozen_model, config):
    raw,db,frozen_model=map(lambda p:Path(p).resolve(),(raw,db,frozen_model))
    if db in (raw,frozen_model) or (db.exists() and (db.samefile(raw) or db.samefile(frozen_model))):
        raise ValueError('DB đích phải khác raw và DB kiểm chứng chính thức')
    with closing(sqlite3.connect(frozen_model.as_uri()+'?mode=ro',uri=True)) as reference:
        model=reference.execute('SELECT config_json,params_json FROM models ORDER BY model_id LIMIT 1').fetchone()
        if model is None:
            raise ValueError('Chưa có mô hình đã fit')
        stored,params=map(json.loads,model)
        evaluation=params.get('evaluation')
        if not evaluation:
            raise ValueError('Chưa có kết quả kiểm chứng chính thức')
    if raw_source(raw)!=stored['source']:
        raise ValueError('Nguồn raw khác mô hình đã fit')
    days=sorted(set(params['train_days']+params['test_days']))
    db.parent.mkdir(parents=True,exist_ok=True)
    work=Path(tempfile.mkdtemp(prefix='hct_batch_',dir=db.parent))
    manifest={'raw':str(raw),'raw_open':'mode=ro; query_only; read transaction',
              'target':str(db),'frozen_model':str(frozen_model),'days':days,'timings':{},'status':'running'}
    def save():
        (work/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    def phase(name,function):
        print('START '+name,flush=True)
        start=time.perf_counter()
        try:
            value=function()
            print('DONE '+name,flush=True)
            return value
        finally:
            manifest['timings'][name]=round(time.perf_counter()-start,3)
            save()
    cfg=deepcopy(config)
    cfg['paths']={'raw_db':str(work/'raw_snapshot.db'),'hct_db':str(work/'prepared.db')}
    save()
    start=time.perf_counter()
    try:
        manifest['input_counts']=phase('snapshot_readonly',lambda:snapshot(raw,work/'raw_snapshot.db',days))
        manifest['clean']=phase('clean',lambda:clean(work/'raw_snapshot.db',work/'prepared.db',cfg))
        manifest['grid_rows']=phase('grid',lambda:build_grid(work/'prepared.db',work/'raw_snapshot.db',cfg))
        result=phase('score_frozen_verify',lambda:score_database(work/'prepared.db',work/'raw_snapshot.db',cfg,frozen_model=frozen_model))
        manifest['model_id']=result['model_id']
        phase('publish',lambda:publish(work/'prepared.db',db,work/'previous_hct.db'))
        with closing(sqlite3.connect(db.as_uri()+'?mode=ro',uri=True)) as check:
            current=json.loads(check.execute('SELECT params_json FROM models WHERE model_id=?',(result['model_id'],)).fetchone()[0])
            assert current==params
            manifest['observations']=check.execute('SELECT trading_date,COUNT(*) FROM observations GROUP BY trading_date ORDER BY trading_date').fetchall()
        manifest['evaluation_unchanged']=True
        manifest['status']='complete'
    except Exception:
        manifest['status']='failed'
        raise
    finally:
        manifest['timings']['total']=round(time.perf_counter()-start,3)
        save()
    return {'db':str(db),'manifest':str(work/'manifest.json'),**manifest}
