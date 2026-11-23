"""FR-60: real incremental reads, exact batch parity and frozen past models."""
from contextlib import closing
from copy import deepcopy
from datetime import timedelta
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3

import pytest
from hct.config import load_config
from hct.sources.mock import generate_mock
from hct.data.clean import clean
from hct.finance.grid import build_grid
from hct.analytics.pipeline import score_database
from hct.live import cycle, run_live
from hct.timeutil import parse_ts

DAY='2026-11-06'


def copy_db(source,target):
    with closing(sqlite3.connect(Path(source).resolve().as_uri()+'?mode=ro',uri=True)) as reader,closing(sqlite3.connect(target)) as writer:
        reader.backup(writer)
    return target


@pytest.fixture(scope='module')
def live_inputs(tmp_path_factory):
    folder=tmp_path_factory.mktemp('live-flow')
    raw=folder/'full.db'
    generate_mock(raw)
    with closing(sqlite3.connect(raw)) as conn,conn:
        # Target-day silence and a late, nonduplicate out-of-order event.
        conn.execute('DELETE FROM raw_messages WHERE trading_day=? AND recv_ts>=? AND recv_ts<?',(DAY,DAY+' 10:20:00',DAY+' 10:23:00'))
        payload=json.loads(conn.execute("SELECT payload FROM raw_messages WHERE trading_day=? AND channel='QuoteMessage' ORDER BY id LIMIT 1",(DAY,)).fetchone()[0])
        payload['trading_time']=DAY.replace('-','/')+' 09:30:00'
        payload['bid_volumes'][0]+=123456
        conn.execute('INSERT INTO raw_messages(recv_ts,trading_day,channel,payload) VALUES (?,?,?,?)',
                     (DAY+' 14:46:01',DAY,'QuoteMessage',json.dumps(payload)))
    past=copy_db(raw,folder/'past_raw.db')
    with closing(sqlite3.connect(past)) as conn,conn:
        conn.execute('DELETE FROM raw_messages WHERE trading_day=?',(DAY,))
    cfg=load_config()
    train=folder/'train.db'
    clean(past,train,cfg)
    build_grid(train,past,cfg)
    score_database(train,past,cfg)
    batch=folder/'batch.db'
    clean(raw,batch,cfg)
    build_grid(batch,raw,cfg)
    score_database(batch,raw,cfg)
    with closing(sqlite3.connect(raw)) as conn:
        rows=conn.execute('SELECT * FROM raw_messages WHERE trading_day=? ORDER BY id',(DAY,)).fetchall()
    return {'raw':raw,'train':train,'batch':batch,'rows':rows,'cfg':cfg}


def start(live_inputs,tmp_path):
    raw=copy_db(live_inputs['raw'],tmp_path/'stream.db')
    db=copy_db(live_inputs['train'],tmp_path/'live.db')
    with closing(sqlite3.connect(raw)) as conn,conn:
        conn.execute('DELETE FROM raw_messages')
    return raw,db


def snapshot(db,table,day=True):
    with closing(sqlite3.connect(db)) as conn:
        columns=[row[1] for row in conn.execute(f'PRAGMA table_info({table})') if row[1]!='model_id']
        sql='SELECT '+','.join(columns)+f' FROM {table}'
        if day:
            sql+=' WHERE trading_date=?'
        return conn.execute(sql+' ORDER BY 1,2,3',(DAY,) if day else ()).fetchall()


def test_incremental_slices_restart_and_exact_batch_parity(live_inputs,tmp_path,monkeypatch):
    from hct.analytics import pipeline
    raw,db=start(live_inputs,tmp_path)
    with closing(sqlite3.connect(db)) as conn:
        models=conn.execute('SELECT * FROM models').fetchall()
    def no_fit(*args,**kwargs):
        raise AssertionError('Live must never fit')
    monkeypatch.setattr(pipeline,'fit_ecdfs',no_fit)
    monkeypatch.setattr(pipeline,'fit_calibrator',no_fit)
    original=sqlite3.connect
    traces=[]
    def observed(path,*args,**kwargs):
        conn=original(path,*args,**kwargs)
        if str(path).startswith(raw.resolve().as_uri()):
            assert 'mode=ro' in str(path) and kwargs.get('uri')
            conn.set_trace_callback(traces.append)
        return conn
    monkeypatch.setattr(sqlite3,'connect',observed)
    remaining=list(live_inputs['rows'])
    last=0
    consumed=0
    for stamp in ('09:45:00','11:30:00','13:30:00','14:59:59'):
        now=parse_ts(DAY+' '+stamp)
        batch=[row for row in remaining if row[1]<=DAY+' '+stamp]
        remaining=[row for row in remaining if row[1]>DAY+' '+stamp]
        with closing(sqlite3.connect(raw)) as conn,conn:
            conn.executemany('INSERT INTO raw_messages VALUES (?,?,?,?,?)',batch)
        digest=hashlib.sha256(raw.read_bytes()).digest()
        traces.clear()
        result=cycle(raw,db,live_inputs['cfg'],now=now)
        assert result['new_messages']==len(batch)
        payload_reads=[query for query in traces if 'SELECT * FROM raw_messages' in query]
        assert len(payload_reads)==1 and f'id>{last}' in payload_reads[0]
        assert hashlib.sha256(raw.read_bytes()).digest()==digest
        consumed+=len(batch)
        last=result['last_id']
        # New connections and state restored from committed DB, including no-new-data cycles.
        again=cycle(raw,db,live_inputs['cfg'],now=now)
        assert again['new_messages']==0 and again['last_id']==last
        with closing(sqlite3.connect(db)) as conn:
            assert conn.execute('SELECT * FROM models').fetchall()==models
            assert conn.execute('SELECT MAX(slot) FROM grid_states WHERE trading_date=?',(DAY,)).fetchone()[0]<=stamp[:5]
    assert consumed==len(live_inputs['rows'])
    for table in ('book_events','grid_states','scores'):
        assert snapshot(db,table)==snapshot(live_inputs['batch'],table)
    with closing(sqlite3.connect(db)) as actual,closing(sqlite3.connect(live_inputs['batch'])) as expected:
        ids=[row[0] for row in live_inputs['rows']]
        placeholders=','.join('?' for _ in ids)
        query=f'SELECT * FROM rejected_messages WHERE raw_id IN ({placeholders}) ORDER BY raw_id'
        assert actual.execute(query,ids).fetchall()==expected.execute(query,ids).fetchall()
        assert actual.execute('SELECT COUNT(*) FROM scores WHERE model_id=?',(models[0][0],)).fetchone()[0]>0
        quality="SELECT metric,value FROM data_quality WHERE trading_date=? AND metric!='rest_close_agreement' ORDER BY metric"
        assert actual.execute(quality,(DAY,)).fetchall()==expected.execute(quality,(DAY,)).fetchall()
        assert actual.execute("SELECT value FROM data_quality WHERE trading_date=? AND metric='gap_slots'",(DAY,)).fetchone()[0]>0
        assert actual.execute("SELECT value FROM data_quality WHERE trading_date=? AND metric='rejected:out_of_order'",(DAY,)).fetchone()[0]>0


def test_failed_cycle_rolls_back_checkpoint_and_retries(live_inputs,tmp_path,monkeypatch):
    import hct.live as live
    raw,db=start(live_inputs,tmp_path)
    with closing(sqlite3.connect(raw)) as conn,conn:
        conn.executemany('INSERT INTO raw_messages VALUES (?,?,?,?,?)',live_inputs['rows'][:15])
    original=live.MessageCleaner.to_book_event
    count=0
    def fail(self,*args,**kwargs):
        nonlocal count
        count+=1
        if count==3:
            raise RuntimeError('injected failure')
        return original(self,*args,**kwargs)
    monkeypatch.setattr(live.MessageCleaner,'to_book_event',fail)
    with pytest.raises(RuntimeError):
        cycle(raw,db,live_inputs['cfg'],now=parse_ts(DAY+' 10:00:00'))
    with closing(sqlite3.connect(db)) as conn:
        assert conn.execute('SELECT COUNT(*) FROM live_checkpoint').fetchone()[0]==0
        assert conn.execute('SELECT COUNT(*) FROM book_events WHERE trading_date=?',(DAY,)).fetchone()[0]==0
    monkeypatch.setattr(live.MessageCleaner,'to_book_event',original)
    original_cycle=live._cycle
    attempts=[]
    def locked(*args,**kwargs):
        attempts.append(1)
        if len(attempts)==1:
            raise sqlite3.OperationalError('database is locked')
        return original_cycle(*args,**kwargs)
    monkeypatch.setattr(live,'_cycle',locked)
    sleeps=[]
    result=cycle(raw,db,live_inputs['cfg'],now=parse_ts(DAY+' 10:00:00'),sleep=sleeps.append)
    assert result['new_messages']==15 and len(attempts)==2 and sleeps==[.2]


def test_model_guard_and_intraday_pin(live_inputs,tmp_path):
    raw,db=start(live_inputs,tmp_path)
    now=parse_ts(DAY+' 10:00:00')
    first=cycle(raw,db,live_inputs['cfg'],now=now)
    with closing(sqlite3.connect(db)) as conn,conn:
        old=conn.execute('SELECT * FROM models').fetchone()
        conn.execute('INSERT INTO models VALUES (?,?,?,?,?)',('new-model',DAY+' 10:01:00',old[2],old[3],old[4]))
    assert cycle(raw,db,live_inputs['cfg'],now=now)['model_id']==first['model_id']
    changed=deepcopy(live_inputs['cfg'])
    changed['features']['w_minutes']+=1
    with pytest.raises(ValueError,match='snapshot'):
        cycle(raw,db,changed,now=now)
    # Same-day-trained models cannot bootstrap a live session.
    with closing(sqlite3.connect(db)) as conn,conn:
        conn.execute('DELETE FROM live_checkpoint')
        for row in conn.execute('SELECT model_id,params_json FROM models').fetchall():
            params=json.loads(row[1]); params['train_days']=[DAY]
            conn.execute('UPDATE models SET train_days=?,params_json=? WHERE model_id=?',(json.dumps([DAY]),json.dumps(params),row[0]))
    with pytest.raises(ValueError,match='ngày trước'):
        cycle(raw,db,live_inputs['cfg'],now=now)


def test_automatic_stop_at_1500_without_waiting(monkeypatch):
    import hct.live as live
    now=[parse_ts(DAY+' 14:59:45')]
    calls=[]; waits=[]
    monkeypatch.setattr(live,'cycle',lambda *a,**k:calls.append(k['now']))
    def sleep(seconds):
        waits.append(seconds); now[0]+=timedelta(seconds=seconds)
    run_live('unused-raw','unused-db',30,clock=lambda:now[0],sleep=sleep)
    assert len(calls)==1 and waits==[15]
    run_live('unused-raw','unused-db',30,clock=lambda:now[0],sleep=sleep)
    assert len(calls)==1
    with pytest.raises(ValueError):
        run_live('x','y',0)


def test_actual_raw_lock_retries_read_only(live_inputs,tmp_path):
    raw,db=start(live_inputs,tmp_path)
    waits=[]
    with closing(sqlite3.connect(raw)) as producer:
        producer.execute('PRAGMA journal_mode=DELETE')
        producer.execute('BEGIN EXCLUSIVE')
        before=hashlib.sha256(raw.read_bytes()).digest()
        def unlock(seconds):
            waits.append(seconds)
            producer.rollback()
        result=cycle(raw,db,live_inputs['cfg'],now=parse_ts(DAY+' 10:00:00'),sleep=unlock)
        assert result['new_messages']==0 and waits==[.2]
        assert hashlib.sha256(raw.read_bytes()).digest()==before


def test_no_checkpoint_on_metadata_change_or_future_raw(live_inputs,tmp_path):
    raw,db=start(live_inputs,tmp_path)
    result=cycle(raw,db,live_inputs['cfg'],now=parse_ts(DAY+' 10:00:00'))
    with closing(sqlite3.connect(raw)) as conn,conn:
        row=live_inputs['rows'][0]
        conn.execute('INSERT INTO raw_messages VALUES (?,?,?,?,?)',(row[0],row[1],'2026-11-07',row[3],row[4]))
    with pytest.raises(ValueError,match='tương lai'):
        cycle(raw,db,live_inputs['cfg'],now=parse_ts(DAY+' 10:00:00'))
    with closing(sqlite3.connect(raw)) as conn,conn:
        conn.execute('DELETE FROM raw_messages')
        conn.execute('UPDATE daily_ohlc SET volume=volume+1 WHERE trading_date=?',('2026-11-02',))
    with pytest.raises(ValueError,match='thay đổi'):
        cycle(raw,db,live_inputs['cfg'],now=parse_ts(DAY+' 10:00:00'))
    with closing(sqlite3.connect(db)) as conn:
        assert conn.execute('SELECT last_id FROM live_checkpoint').fetchone()[0]==result['last_id']


def test_cli_live_arguments_without_connecting(monkeypatch,tmp_path):
    from hct.cli import main
    import hct.live as live
    calls=[]
    monkeypatch.setattr(live,'run_live',lambda *args:calls.append(args))
    monkeypatch.setattr(live,'enable_console_logging',lambda:None)
    raw,db=tmp_path/'raw.db',tmp_path/'derived.db'
    assert main(['live','--raw',str(raw),'--db',str(db),'--every','30'])==0
    assert calls[0][:3]==(raw,db,30)
    assert not raw.exists() and not db.exists()


def test_live_cli_console_shows_progress_and_stop(tmp_path):
    import subprocess
    import sys
    code = '''
from datetime import timedelta
from hct.cli import main
from hct.timeutil import parse_ts
import hct.live as live
clock=[parse_ts('2026-11-06 14:59:50')]
runner=live.run_live
def sleep(seconds):
    clock[0]+=timedelta(seconds=seconds)
def fake_cycle(*args,**kwargs):
    return dict(updated_at='2026-11-06 14:59:50',new_messages=4,n_scores=2,last_id=4,latest_event_ts='2026-11-06 14:59:49')
live.cycle=fake_cycle
live.run_live=lambda raw,db,every,cfg:runner(raw,db,every,cfg,clock=lambda:clock[0],sleep=sleep)
raise SystemExit(main(['live','--raw','unopened-raw.db','--db','unopened-derived.db','--every','30']))
'''
    process=subprocess.run([sys.executable,'-X','utf8','-c',code],cwd=Path(__file__).resolve().parents[1],capture_output=True,encoding='utf-8',check=True)
    assert 'Mở Streamlit ở terminal khác' in process.stdout
    for text in ('Bắt đầu chu kỳ','tin mới=4','ID=4','Chờ','Đã đến 15:00'):
        assert text in process.stderr
