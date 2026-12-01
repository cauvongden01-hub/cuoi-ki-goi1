"""UI pair supervision and DB isolation. No SDK/network/credential access."""
from contextlib import closing
from copy import deepcopy
import json
from pathlib import Path
import sqlite3
import subprocess

import pytest
from hct.config import load_config
from hct.db import init_db
from hct.timeutil import parse_ts
from hct import live_session as session
from tests.test_collector_control import setup


def model_db(path, source='real'):
    init_db(path)
    cfg=deepcopy(load_config());cfg['source']=source
    with closing(sqlite3.connect(path)) as c,c:
        c.execute('INSERT INTO models VALUES (?,?,?,?,?)',('frozen','2026-11-19',json.dumps(cfg),json.dumps(['2026-11-17']),json.dumps({'train_days':['2026-11-17']})))
    return path


@pytest.mark.parametrize('case',['user_stop','end_day','collector_dead','scorer_dead','spawn_failed'])
def test_pair_stops_both_on_every_exit(tmp_path,case):
    stop=tmp_path/'stop';status=tmp_path/'status';children=[];commands=[]
    now=[parse_ts('2026-12-01 14:59:59')]
    class Child:
        def __init__(self,index):self.index=index;self.pid=index+900;self.done=False
        def poll(self):
            if case=='end_day':
                now[0]=parse_ts('2026-12-01 15:00:00');self.done=True
            return 1 if self.done else None
        def wait(self,timeout):self.done=True;return 0
    def spawn(command,**options):
        commands.append(command)
        assert options['stdin']==options['stdout']==options['stderr']==subprocess.DEVNULL
        if case=='spawn_failed' and len(children)==1:raise OSError('do not display exception details')
        child=Child(len(children));children.append(child);return child
    def sleep(_):
        if case=='user_stop':stop.touch()
        if case=='end_day':now[0]=parse_ts('2026-12-01 15:00:00')
        if case=='collector_dead':children[0].done=True
        if case=='scorer_dead':children[1].done=True
    session.run_session(tmp_path/'raw.db',tmp_path/'hct_live.db',tmp_path/'hct.db',stop,status,
        clock=lambda:now[0],spawn=spawn,sleep=sleep,prepare=lambda *args:None)
    assert all(c.done for c in children)
    assert stop.exists()
    assert commands[0][1:4]==['-m','hct','collect']
    assert commands[1][1:4]==['-m','hct','live']
    assert commands[1][commands[1].index('--every')+1]=='30'
    assert commands[1][commands[1].index('--db')+1]==str(tmp_path/'hct_live.db')
    assert all('--parent-pid' in cmd and '--stop-file' in cmd for cmd in commands)
    assert json.loads(status.read_text())=={'state':'stopped' if case in ('user_stop','end_day') else 'error'}


def test_seed_copies_only_frozen_model_without_touching_replay_or_raw(tmp_path):
    replay=model_db(tmp_path/'hct.db');raw=tmp_path/'raw.db';raw.write_bytes(b'not opened')
    before=replay.read_bytes();target=tmp_path/'hct_live.db'
    session.seed_model(raw,target,replay,load_config(),parse_ts('2026-12-01 10:00:00'))
    with closing(sqlite3.connect(target)) as c:
        assert c.execute('SELECT model_id FROM models').fetchall()==[('frozen',)]
        assert c.execute('SELECT COUNT(*) FROM scores').fetchone()[0]==0
        assert c.execute('SELECT COUNT(*) FROM observations').fetchone()[0]==0
        assert c.execute('SELECT COUNT(*) FROM eval_results').fetchone()[0]==0
    assert replay.read_bytes()==before and raw.read_bytes()==b'not opened'


@pytest.mark.parametrize('name',['hct.db','hct_demo.db','raw.db'])
def test_refuse_protected_outputs_before_any_write(tmp_path,name):
    replay=model_db(tmp_path/'hct.db');before=replay.read_bytes()
    with pytest.raises(ValueError):
        session.seed_model(tmp_path/'raw.db',tmp_path/name,replay,load_config(),parse_ts('2026-12-01 10:00:00'))
    assert replay.read_bytes()==before


def test_refuse_hardlinked_replay(tmp_path):
    replay=model_db(tmp_path/'hct.db');live=tmp_path/'hct_live.db';live.hardlink_to(replay)
    with pytest.raises(ValueError):session.validate_paths(tmp_path/'raw.db',live,replay)


def test_model_must_precede_today_and_have_real_source(tmp_path):
    replay=model_db(tmp_path/'hct.db','mock')
    with pytest.raises(ValueError,match='mô hình cùng nguồn'):
        session.seed_model(tmp_path/'raw.db',tmp_path/'hct_live.db',replay,load_config(),parse_ts('2026-12-01 10:00:00'))
    assert not (tmp_path/'hct_live.db').exists()


@pytest.mark.parametrize('case',['dead_owner','end_day','stop'])
def test_worker_guard_releases_pair_and_bounds_orphan_lifetime(tmp_path,case):
    from hct.process_guard import watch_parent
    stop=tmp_path/'stop';exits=[]
    if case=='stop':stop.touch()
    watch_parent(123,stop,clock=lambda:parse_ts('2026-12-01 '+('15:00:00' if case=='end_day' else '10:00:00')),
                 alive=lambda pid:case!='dead_owner',sleep=lambda _:None,exit_process=exits.append)
    assert stop.exists() and exits==[0]


def test_live_waits_for_master_and_stop_interrupts_sleep(tmp_path,monkeypatch):
    from hct import live
    raw=tmp_path/'raw.db';raw.touch();stop=tmp_path/'stop';calls=[]
    def cycle(*args,**kwargs):calls.append(1);raise ValueError('Chưa có universe/master của hôm nay; chưa tiến checkpoint')
    monkeypatch.setattr(live,'cycle',cycle)
    live.run_live(raw,tmp_path/'hct_live.db',30,clock=lambda:parse_ts('2026-12-01 10:00:00'),
                  sleep=lambda _:stop.touch(),stop_file=stop,wait_for_data=True)
    assert calls==[1] and stop.exists()


def test_ui_routes_live_and_replay_to_distinct_readonly_databases(tmp_path,monkeypatch):
    from streamlit.testing.v1 import AppTest
    replay=model_db(tmp_path/'hct.db','mock');direct=model_db(tmp_path/'hct_live.db','real')
    before={p:p.read_bytes() for p in (replay,direct)}
    monkeypatch.setenv('HCT_DB',str(replay))
    app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/'hct/app/main.py'),default_timeout=45).run()
    assert app.session_state['data_source']=='mock' and not app.exception
    app.button_group(key='view_mode').set_value('Trực tiếp').run()
    assert app.session_state['data_source']=='real' and not app.exception
    app.button_group(key='view_mode').set_value('Phát lại').run()
    assert app.session_state['data_source']=='mock' and not app.exception
    assert all(p.read_bytes()==data for p,data in before.items())


def test_packaging_explicitly_filters_all_live_db_artifacts(tmp_path,monkeypatch):
    from tools import make_submission as packaging
    names=['data/hct_live.db','data/hct_live.db-wal','data/hct_live.db-shm','data/hct_live.db.backup']
    for name in [*names,'data/hct_demo.db','out/official_real_20261117_23_01/summary.json']:
        p=tmp_path/name;p.parent.mkdir(parents=True,exist_ok=True);p.touch()
    monkeypatch.setattr(packaging,'ROOT_FILES',packaging.ROOT_FILES|set(names))
    files={p.as_posix() for p in packaging.payload(tmp_path)}
    assert not files.intersection(names)


def test_owned_children_are_not_misidentified_as_external(setup):
    c,backend=setup;c.start()
    backend.pids.update((322,323));backend.owned.update((322,323))
    assert c.status()['reason'] is None and c.status()['can_stop']
    backend.pids.add(987)
    from hct.app.collector_control import EXTERNAL
    assert c.status()['reason']==EXTERNAL and c.status()['can_stop']
    c.status_file.write_text('{"state":"error"}',encoding='utf-8');c.stop_file.touch()
    backend.owned.clear();backend.pids.difference_update((321,322,323))
    assert c.status()['state']=='Lỗi'


def test_cli_rejects_replay_db_without_calling_live(monkeypatch,capsys):
    from hct.cli import main
    from hct import live
    monkeypatch.setattr(live,'run_live',lambda *args,**kwargs:pytest.fail('Replay DB must not be written'))
    with pytest.raises(SystemExit) as stopped:
        main(['live','--db','data/hct.db'])
    assert stopped.value.code==1
    assert 'DB riêng' in capsys.readouterr().err


def test_external_worker_is_not_stopped_when_our_session_stops(setup,monkeypatch):
    c,backend=setup;c.start();backend.pids.add(987)
    assert c.status()['can_stop']
    # The controller signals only its own stop marker, never external PIDs.
    killed=[]
    monkeypatch.setattr(c,'_finish_stop',lambda pid:killed.append(pid))
    c.stop()
    import time
    deadline=time.monotonic()+1
    while not killed and time.monotonic()<deadline:time.sleep(.01)
    assert killed==[321] and 987 in backend.pids


@pytest.mark.parametrize('crash',[False,True])
def test_real_owned_subprocess_pair_with_fake_sdk_leaves_no_workers(tmp_path,crash):
    import os,signal,sys,time
    from hct.process_guard import parent_alive
    helper=Path(__file__).with_name('fake_pair_process.py')
    owner=subprocess.Popen([sys.executable,str(helper),'owner',str(tmp_path)],
        stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
    pids=[]
    try:
        deadline=time.monotonic()+30
        while time.monotonic()<deadline:
            if all((tmp_path/(role+'.pid')).exists() for role in ('collector','scorer')):
                pids=[int((tmp_path/(role+'.pid')).read_text()) for role in ('collector','scorer')]
                try:
                    with closing(sqlite3.connect((tmp_path/'raw.db').as_uri()+'?mode=ro',uri=True)) as c:
                        if c.execute('SELECT COUNT(*) FROM raw_messages').fetchone()[0]>0:break
                except sqlite3.OperationalError:pass
            time.sleep(.05)
        else:pytest.fail('Fake pair did not become ready')
        if crash:
            actual=int((tmp_path/'owner.pid').read_text())
            if os.name=='nt':
                killed=subprocess.run(['taskkill','/PID',str(actual),'/F'],capture_output=True)
                assert killed.returncode==0,(killed.stdout.decode(errors='replace'),killed.stderr.decode(errors='replace'),owner.poll(),parent_alive(actual))
            else:os.kill(actual,signal.SIGKILL)
        else:(tmp_path/'stop').touch()
        owner.wait(timeout=20)
        deadline=time.monotonic()+15
        while any(parent_alive(pid) for pid in pids) and time.monotonic()<deadline:time.sleep(.05)
        assert all(not parent_alive(pid) for pid in pids)
        if not crash:assert json.loads((tmp_path/'status').read_text())=={'state':'stopped'}
    finally:
        (tmp_path/'stop').touch()
        if owner.poll() is None:owner.terminate();owner.wait(timeout=10)
