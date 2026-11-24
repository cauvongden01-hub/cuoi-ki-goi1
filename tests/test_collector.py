"""T-COL/T-REST: fake SDK only; no environment keys or network."""
from contextlib import closing
from copy import deepcopy
import json
import sqlite3
import threading

import pytest

from hct.config import load_config
from hct.collector import Collector, Store, References, StorageError
from tests.fake_ssi import FakeSDK, FakeClock, QuoteMessage


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    import socket
    def forbidden(*args,**kwargs):
        raise AssertionError('No network permitted in collector tests')
    monkeypatch.setattr(socket.socket,'connect',forbidden)
    monkeypatch.setattr(socket,'create_connection',forbidden)


@pytest.fixture
def setup(tmp_path):
    clock=FakeClock()
    options=deepcopy(load_config()['collector'])
    options['master_min_rows']=2
    store=Store(tmp_path/'fake.db',options,clock)
    yield clock,options,store
    store.close()


def read(store,sql):
    store.flush() if not store.closed else store.check()
    with closing(sqlite3.connect(store.path)) as conn:
        return conn.execute(sql).fetchall()


def events(store):
    return [row[0] for row in read(store,'SELECT event FROM collector_log ORDER BY id')]


def test_raw_first_reconnect_preserves_duplicates_all_fields_and_invalid_text(setup):
    clock,options,store=setup
    raw=' { "unknown": "tiếng Việt", "symbol":"ZAA" } \n'
    sdk=FakeSDK(clock,[[QuoteMessage(),raw,'{broken','disconnect'],[QuoteMessage(),'end']])
    Collector(sdk,store,options,clock=clock).run(references=False)
    rows=read(store,'SELECT channel,payload FROM raw_messages ORDER BY id')
    assert len(rows)==4 and rows[1][1]==raw and rows[2][1]=='{broken'
    assert rows[0]==rows[3]
    assert len(json.loads(rows[0][1])['bid_prices'])==10
    assert json.loads(rows[0][1])['extra']=='giữ đủ trường'
    assert len(sdk.streams)==2
    assert len([x for x in sdk.calls if x[0]=='subscribe_board'])==2
    assert store.total==4
    assert 'connection_lost' in events(store)


@pytest.mark.parametrize('failed',[False,True])
def test_expired_token_refresh_before_reauthentication(setup,failed):
    clock,options,store=setup
    sdk=FakeSDK(clock,[[QuoteMessage(),'expire'],[QuoteMessage(),'end']])
    sdk.refresh_fails=failed
    Collector(sdk,store,options,clock=clock).run(references=False)
    calls=[x[0] for x in sdk.calls if x[0] in ('authenticate','refresh')]
    assert calls==(['authenticate','refresh','authenticate'] if failed else ['authenticate','refresh'])
    assert store.total==2


def test_silence_strictly_greater_than_90_seconds(setup):
    clock,options,store=setup
    sdk=FakeSDK(clock,[[90,1],[QuoteMessage(),'end']])
    Collector(sdk,store,options,clock=clock).run(references=False)
    assert len(sdk.streams)==2 and 'silent' in events(store)
    assert [t for name,t in sdk.calls if name=='stream_close'][0]==91


def test_lunch_silence_does_not_restart(setup):
    clock,options,store=setup
    clock.value=clock.value.replace(hour=12)
    sdk=FakeSDK(clock,[[91,'end']])
    Collector(sdk,store,options,clock=clock).run(references=False)
    assert len(sdk.streams)==1 and 'silent' not in events(store)


@pytest.mark.parametrize('ignore',[False,True])
def test_stop_1500_even_ignore_hours_and_flush_queue(setup,ignore):
    clock,options,store=setup
    clock.value=clock.value.replace(hour=14,minute=59,second=59)
    sdk=FakeSDK(clock,[[QuoteMessage(),1,QuoteMessage()]])
    Collector(sdk,store,options,clock=clock,ignore_hours=ignore).run(references=False)
    assert store.total==1 and 'end_of_day' in events(store)
    assert len([x for x in sdk.calls if x[0]=='stream_close'])==1


def test_start_after_1500_does_not_authenticate_or_request(setup):
    clock,options,store=setup
    clock.value=clock.value.replace(hour=15)
    sdk=FakeSDK(clock)
    Collector(sdk,store,options,clock=clock).run()
    assert not sdk.calls


def test_wait_exception_backoff_and_no_loss(setup):
    clock,options,store=setup
    sdk=FakeSDK(clock,[[QuoteMessage(),'error'],['error'],[QuoteMessage(),'end']])
    Collector(sdk,store,options,clock=clock).run(references=False)
    assert [t for name,t in sdk.calls if name=='connect']==[0,2,6]
    assert store.total==2


def test_master_empty_retries_after_300_and_ohlc_is_paced_once_daily(setup):
    clock,options,store=setup
    sdk=FakeSDK(clock)
    sdk.master=[[],sdk.master_rows()]
    References(sdk,store,options,threading.Event(),clock).run()
    assert len(read(store,'SELECT * FROM master_snapshot'))==2
    assert [x for x in sdk.calls if x[0]=='master'][1][1]>=300
    rest=[t for name,t in sdk.calls if name=='master' or name=='securities' or name.startswith('ohlc:')]
    assert all(b-a>=.3-1e-9 for a,b in zip(rest,rest[1:]))
    assert read(store,'SELECT trading_date,symbol FROM daily_ohlc ORDER BY symbol')==[('2026-11-23','ZAA'),('2026-11-23','ZAB')]
    before=list(sdk.calls)
    References(sdk,store,options,threading.Event(),clock).run()
    assert sdk.calls==before
    assert {'master_empty','master_ok','ohlc_done'}<=set(events(store))


def test_master_old_day_and_error_do_not_count_as_today(setup):
    clock,options,store=setup
    sdk=FakeSDK(clock)
    stale=sdk.master_rows()
    for row in stale:
        row['trading_date']='2026/11/23'
    sdk.master=[ValueError('synthetic'),stale,sdk.master_rows()]
    References(sdk,store,options,threading.Event(),clock).run()
    assert [t for name,t in sdk.calls if name=='master']==pytest.approx([0,300.6,600.6],abs=1)
    assert len(read(store,'SELECT * FROM master_snapshot'))==2
    assert 'master_failed' in events(store)


def test_ohlc_failed_symbol_retries_without_reloading_successes(setup):
    clock,options,store=setup
    sdk=FakeSDK(clock)
    sdk.ohlc_fail_once={'ZAA'}
    References(sdk,store,options,threading.Event(),clock).run()
    assert [name for name,t in sdk.calls if name.startswith('ohlc:')]==['ohlc:ZAA','ohlc:ZAB','ohlc:ZAA']
    assert 'ohlc_done' in events(store)


def test_missing_master_stops_at_close_and_logs_unusable_day(setup):
    clock,options,store=setup
    clock.value=clock.value.replace(hour=14,minute=59,second=59)
    sdk=FakeSDK(clock)
    sdk.master=[[]]
    References(sdk,store,options,threading.Event(),clock).run()
    assert not read(store,'SELECT * FROM master_snapshot')
    assert 'master_missing' in events(store)


def test_clock_skew_warns_once_without_stopping_raw(setup,caplog):
    clock,options,store=setup
    sdk=FakeSDK(clock,[[QuoteMessage(trading_time='2026/11/24 09:00:00'),QuoteMessage(),'end']])
    Collector(sdk,store,options,clock=clock).run(references=False)
    assert store.total==2 and events(store).count('clock_skew')==1
    assert 'đồng bộ giờ Windows' in caplog.text


def test_writer_failures_are_not_silent(tmp_path):
    options=load_config()['collector']
    store=Store(tmp_path/'broken.db',options)
    store.enqueue('sql',('INSERT INTO missing_table VALUES(?)',[(1,)]))
    with pytest.raises(StorageError,match='Lỗi ghi SQLite'):
        store.flush()
    with pytest.raises(StorageError):
        store.close()
    assert not store.thread.is_alive()


def test_cli_only_collect_loads_market_boundary(monkeypatch,tmp_path):
    import hct.collector as module
    from hct.cli import main
    calls=[]
    monkeypatch.setattr(module,'collect',lambda *a,**k:calls.append((a,k)))
    assert main(['collect','--db',str(tmp_path/'raw.db'),'--env-file',str(tmp_path/'fake.env')])==0
    assert calls[0][0][0]==tmp_path/'raw.db'
    assert not (tmp_path/'raw.db').exists()


def test_environment_sdk_boundary_and_secret_error_redaction(monkeypatch,setup,caplog,capsys):
    import secrets
    import sys
    from types import ModuleType
    import hct.sources.ssi as source
    clock,options,store=setup
    # Ephemeral fake strings only; never read the actual process keys or .env.
    key,secret=secrets.token_urlsafe(24),secrets.token_urlsafe(24)
    monkeypatch.setattr(source.os,'environ',{'SSI_API_KEY':key,'SSI_API_SECRET':secret})
    paths=[]
    monkeypatch.setattr(source,'load_env',lambda path:paths.append(path))
    fake=FakeSDK(clock,[['error'],['end']])
    fake.error_text=key+secret
    module=ModuleType('ssi_sdk')
    module.Auth,module.Data,module.Stream=fake.Auth,fake.Data,fake.Stream
    configurations=[]
    module.Config=lambda **kwargs:configurations.append(kwargs) or object()
    enums=ModuleType('ssi_sdk.enums')
    enums.Board=fake.Board
    monkeypatch.setitem(sys.modules,'ssi_sdk',module)
    monkeypatch.setitem(sys.modules,'ssi_sdk.enums',enums)
    sdk=source.from_environment('synthetic-env-only')
    assert paths==['synthetic-env-only']
    assert configurations[0]['api_key']==key and configurations[0]['api_secret']==secret
    assert configurations[0]['client_id']=='' and not configurations[0]['auto_reconnect']
    Collector(sdk,store,options,clock=clock).run(references=False)
    output=capsys.readouterr()
    text=caplog.text+output.out+output.err+str(read(store,'SELECT * FROM collector_log'))
    assert key not in text and secret not in text
    assert key.encode() not in store.path.read_bytes() and secret.encode() not in store.path.read_bytes()


def test_missing_environment_never_imports_sdk(monkeypatch):
    import hct.sources.ssi as source
    monkeypatch.setattr(source.os,'environ',{})
    monkeypatch.setattr(source,'load_env',lambda path:None)
    with pytest.raises(ValueError,match='Thiếu SSI_API_KEY'):
        source.from_environment('synthetic-env-only')


def test_clean_warns_when_daily_master_missing(tmp_path,caplog):
    from hct.data.clean import clean
    from hct.db import init_db
    from hct.sources.ssi import encode_message
    raw=init_db(tmp_path/'raw.db','raw')
    with closing(sqlite3.connect(raw)) as conn,conn:
        conn.execute('INSERT INTO raw_messages(recv_ts,trading_day,channel,payload) VALUES(?,?,?,?)',
                     ('2026-11-24 09:15:00','2026-11-24',*encode_message(QuoteMessage())))
        conn.execute('INSERT INTO daily_ohlc VALUES(?,?,?,?,?,?,?,?)',
                     ('2026-11-23','ZAA',1,1,1,1,1000,1000))
    stats=clean(raw,tmp_path/'clean.db',load_config())
    assert stats['rejected:missing_reference_prices']==1
    assert 'Thiếu master_snapshot ngày 2026-11-24' in caplog.text


def test_reference_worker_failure_stops_collector_and_drains_raw(monkeypatch,setup):
    import hct.collector as module
    clock,options,store=setup
    sdk=FakeSDK(clock)
    def fail(self):
        raise ValueError('synthetic worker error')
    monkeypatch.setattr(module.References,'_run',fail)
    with pytest.raises(StorageError,match='metadata'):
        Collector(sdk,store,options,clock=clock).run()
    assert not store.thread.is_alive()


def test_object_fields_decimal_and_enum_are_preserved():
    from dataclasses import dataclass
    from decimal import Decimal
    from enum import Enum
    from hct.sources.ssi import encode_message
    class Board(Enum):
        HOSE='HOSE'
    @dataclass
    class Message:
        board: object
        value: object
        unknown: object
    _,text=encode_message(Message(Board.HOSE,Decimal('1.234567890123456789'),{'nested':[0,None,'Việt']}))
    assert json.loads(text)=={'_type':'Message','board':'HOSE','value':'1.234567890123456789','unknown':{'nested':[0,None,'Việt']}}


@pytest.mark.parametrize('kind',['mock','derived'])
def test_refuse_other_database_before_modifying_it(tmp_path,kind):
    from hct.db import init_db
    path=init_db(tmp_path/'other.db','hct' if kind=='derived' else 'raw')
    if kind=='mock':
        with closing(sqlite3.connect(path)) as conn,conn:
            conn.execute('PRAGMA application_id=1212372045')
    before=path.read_bytes()
    with pytest.raises(ValueError,match='DB raw real riêng'):
        Store(path,load_config()['collector'])
    assert before==path.read_bytes()


def test_backoff_still_stops_at_1500(setup):
    clock,options,store=setup
    clock.value=clock.value.replace(hour=14,minute=59,second=59)
    sdk=FakeSDK(clock,[['error']])
    Collector(sdk,store,options,clock=clock).run(references=False)
    assert clock.value.hour==15 and clock.value.minute==clock.value.second==0
    assert len(sdk.streams)==1


def test_stream_keeps_raw_while_metadata_is_in_flight(monkeypatch,setup):
    import hct.collector as module
    clock,options,store=setup
    first=threading.Event()
    completed=threading.Event()
    sdk=FakeSDK(clock,[[QuoteMessage(),'end']])
    original_data,original_stream=sdk.Data,sdk.Stream
    original_run=module.References.run
    def data(auth):
        value=original_data(auth)
        original=value.get_master_data
        def master():
            assert first.wait(3)
            assert len(read(store,'SELECT * FROM raw_messages'))==1
            return original()
        value.get_master_data=master
        return value
    def stream(auth):
        value=original_stream(auth)
        original=value.wait
        def wait(timeout_ms):
            if first.is_set():
                assert completed.wait(3)
            original(timeout_ms)
            first.set()
        value.wait=wait
        return value
    def references(self):
        try:
            original_run(self)
        finally:
            completed.set()
    sdk.Data,sdk.Stream=data,stream
    monkeypatch.setattr(module.References,'run',references)
    Collector(sdk,store,options,clock=clock).run()
    assert store.total==1 and 'ohlc_done' in events(store)
    assert len(read(store,'SELECT * FROM master_snapshot'))==2
