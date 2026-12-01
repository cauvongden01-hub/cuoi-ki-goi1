"""Process/SDK doubles only. Never open project dotenv or start a real collector."""
from contextlib import closing
import json
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import threading
import time

import pytest
from streamlit.testing.v1 import AppTest

from hct.app.collector_control import Controller, Platform, ROOT, MISSING, OUTSIDE, EXTERNAL, FAILURE
from hct.timeutil import parse_ts


class Processes:
    def __init__(self):
        self.pids=set(); self.owned=set(); self.launches=[]; self.config=True
    def inventory(self,root,stop=None): return set(self.owned if stop else self.pids)
    def alive(self,root,pid,stop): return pid in self.pids
    def configured(self,root): return self.config
    def spawn(self,root,raw,stop,status):
        pid=321; self.pids.add(pid); self.owned.add(pid)
        self.launches.append((root,raw,stop,status)); return pid
    def terminate(self,pid,kill=False): self.pids.discard(pid); self.owned.discard(pid)


@pytest.fixture
def setup(tmp_path):
    shutil.copyfile(ROOT/'config.yaml',tmp_path/'config.yaml')
    # File existence only; no credentials needed for controller tests.
    (tmp_path/'.env').touch()
    backend=Processes()
    return Controller(tmp_path,backend,lambda:parse_ts('2026-11-24 10:00:00')),backend


def test_start_duplicate_rerun_and_clean_stop(setup,monkeypatch):
    controller,backend=setup
    controller.start(); controller.start()
    second=Controller(controller.root,backend,controller.clock); second.start()
    assert len(backend.launches)==1 and controller.pid_file.read_text()=='321'
    assert second.status()['state']=='Đang chạy'
    # Stop runs in a background thread; the collector obeys its stop marker.
    def obey(root,pid,stop):
        if stop.exists(): backend.pids.discard(pid)
        return pid in backend.pids
    monkeypatch.setattr(backend,'alive',obey)
    second.stop()
    deadline=time.monotonic()+2
    while controller.pid_file.exists() and time.monotonic()<deadline: time.sleep(.01)
    assert not controller.pid_file.exists()
    assert second.status()['state']=='Đã dừng'


def test_abrupt_death_and_restart(setup):
    c,b=setup; c.start(); b.pids.clear(); b.owned.clear()
    state=c.status()
    assert state['state']=='Lỗi' and state['message']==FAILURE and not c.pid_file.exists()
    c.start(); assert len(b.launches)==2 and c.status()['state']=='Đang chạy'


@pytest.mark.parametrize('missing_file',[True,False])
def test_missing_configuration_never_launches(setup,missing_file):
    c,b=setup
    if missing_file: (c.root/'.env').unlink()
    else: b.config=False
    assert c.status()['reason']==MISSING
    c.start(); assert not b.launches


@pytest.mark.parametrize('stamp',['2026-11-24 08:59:59','2026-11-24 15:00:00'])
def test_outside_hours(setup,stamp):
    c,b=setup; c.clock=lambda:parse_ts(stamp)
    assert c.status()['reason']==OUTSIDE
    c.start(); assert not b.launches


def test_external_collector_and_stale_pid_reuse_are_never_killed(setup):
    c,b=setup; b.pids.add(987)
    assert c.status()['reason']==EXTERNAL
    c.start(); c.stop(); assert not b.launches and b.pids=={987}
    c.data.mkdir(exist_ok=True); c.pid_file.write_text('987')
    # Identity check must not mistake an unrelated process for our child.
    b.alive=lambda root,pid,stop:pid in b.owned
    assert c.status()['reason']==EXTERNAL
    c.stop(); assert b.pids=={987}


def test_natural_end_of_day_and_sanitized_runtime_error(setup):
    c,b=setup; c.start()
    c.status_file.write_text(json.dumps({'state':'error','detail':'FAKE-SENSITIVE-DO-NOT-DISPLAY'}))
    assert c.status()['state']=='Lỗi' and c.status()['can_stop']
    c.status_file.write_text('{"state":"stopped"}'); b.pids.clear(); b.owned.clear()
    assert c.status()['state']=='Đã dừng' and not c.pid_file.exists()


def test_spawn_discards_output_and_never_passes_credentials(tmp_path,monkeypatch):
    calls=[]
    class Child: pid=123
    def spawn(command,**kwargs): calls.append((command,kwargs)); return Child()
    monkeypatch.setattr(subprocess,'Popen',spawn)
    Platform().spawn(tmp_path,tmp_path/'raw.db',tmp_path/'stop',tmp_path/'status')
    command,options=calls[0]
    assert command[1:3]==['-m','hct.live_session']
    assert command[command.index('--db')+1].endswith('hct_live.db')
    assert int(command[command.index('--ui-parent-pid')+1])>0
    assert options['stdout']==options['stderr']==options['stdin']==subprocess.DEVNULL
    assert 'env' not in options and 'shell' not in options
    assert not any('SECRET' in str(v) or 'API_KEY' in str(v) for v in command)


def test_simultaneous_starts_are_serialized(setup):
    c,b=setup
    barrier=threading.Barrier(2)
    def start():
        barrier.wait(); Controller(c.root,b,c.clock).start()
    threads=[threading.Thread(target=start) for _ in range(2)]
    for thread in threads: thread.start()
    for thread in threads: thread.join(timeout=2)
    assert len(b.launches)==1 and all(not thread.is_alive() for thread in threads)


def test_probe_and_process_inventory_capture_no_sensitive_output(tmp_path,monkeypatch):
    calls=[]
    def run(command,**kwargs):
        calls.append((command,kwargs))
        return subprocess.CompletedProcess(command,0,b'123\n',b'')
    monkeypatch.setattr(subprocess,'run',run)
    platform=Platform()
    assert platform.configured(tmp_path)
    assert calls[0][1]['stdout']==calls[0][1]['stderr']==subprocess.DEVNULL
    assert calls[0][0][-1]=='--check-config' and 'env' not in calls[0][1]
    assert platform.inventory(tmp_path)=={123}
    assert calls[1][1]['stderr']==subprocess.DEVNULL


def test_force_stop_escalates_only_owned_process(setup,monkeypatch):
    from types import SimpleNamespace
    from hct.app import collector_control
    c,b=setup;c.start();c.stop_file.touch();actions=[]
    ticks=[0.]
    def monotonic(): ticks[0]+=1;return ticks[0]
    monkeypatch.setattr(collector_control,'time',SimpleNamespace(monotonic=monotonic,sleep=lambda _:None))
    def terminate(pid,kill=False):
        actions.append(kill)
        if kill: b.pids.clear();b.owned.clear()
    b.terminate=terminate
    c._finish_stop(321)
    assert actions==[False,True] and not c.pid_file.exists()


def test_errors_do_not_echo_exception_text(setup,caplog,capsys):
    c,b=setup
    def fail(*args): raise RuntimeError('FAKE-SENSITIVE-DO-NOT-DISPLAY C:/hidden/path')
    b.spawn=fail; c.start()
    assert c.status()['state']=='Lỗi'
    assert 'FAKE-SENSITIVE' not in str(c.status())+caplog.text+str(capsys.readouterr())


def test_collector_runtime_probe_uses_only_child_loader(tmp_path,monkeypatch,capsys):
    from hct.collector_runtime import configured
    from hct import config
    monkeypatch.setenv('SSI_API_KEY','FAKE-KEY-FOR-TEST')
    monkeypatch.setenv('SSI_API_SECRET','FAKE-SECRET-FOR-TEST')
    seen=[]; monkeypatch.setattr(config,'load_env',lambda path:seen.append(path))
    assert configured(tmp_path/'fake.env') and seen==[tmp_path/'fake.env']
    assert capsys.readouterr().out==''


def test_fake_sdk_control_signals_flush_raw_and_never_leak(tmp_path,monkeypatch,caplog):
    from hct.collector import Collector,Store
    from hct.collector_runtime import Control
    from hct.config import load_config
    from tests.fake_ssi import FakeSDK,FakeClock,QuoteMessage
    clock=FakeClock(); options=load_config()['collector']
    store=Store(tmp_path/'fake.db',options,clock)
    control=Control(tmp_path/'stop',tmp_path/'status'); store.control=control
    sdk=FakeSDK(clock,[[QuoteMessage(),'error'],[QuoteMessage(),'end']])
    sdk.error_text='FAKE-SENSITIVE-DO-NOT-DISPLAY'
    Collector(sdk,store,options,clock=clock).run(references=False)
    assert json.loads((tmp_path/'status').read_text())=={'state':'stopped'}
    with closing(sqlite3.connect(store.path)) as conn:
        assert conn.execute('SELECT count(*) FROM raw_messages').fetchone()[0]==2
        assert 'FAKE-SENSITIVE' not in str(conn.execute('SELECT * FROM collector_log').fetchall())
    assert 'FAKE-SENSITIVE' not in caplog.text
    stop=threading.Event(); thread=threading.Thread(target=control.watch,args=(stop,));thread.start()
    (tmp_path/'stop').touch(); assert stop.wait(1); thread.join(1)


def test_panel_real_buttons_and_sanitized_messages(setup,monkeypatch):
    from hct.app import collector_panel
    c,b=setup; monkeypatch.setattr(collector_panel,'Controller',lambda:c)
    app=AppTest.from_string('from hct.app.collector_panel import render_collector\nrender_collector()').run()
    assert not app.button(key='collector_start').disabled
    app.button(key='collector_start').click().run()
    assert app.button(key='collector_start').disabled and not app.button(key='collector_stop').disabled
    assert any('Đang chạy' in item.value for item in app.markdown)
    c.status_file.write_text('{"state":"error","detail":"FAKE-SENSITIVE"}')
    app.run(); assert not app.exception
    assert not any('FAKE-SENSITIVE' in str(item.value) for item in app.caption)
    def obey(root,pid,stop):
        if stop.exists(): b.pids.discard(pid); b.owned.discard(pid)
        return pid in b.pids
    monkeypatch.setattr(b,'alive',obey)
    app.button(key='collector_stop').click().run()
    deadline=time.monotonic()+2
    while c.pid_file.exists() and time.monotonic()<deadline: time.sleep(.01)
    app.run()
    assert not app.exception and any('Đã dừng' in item.value for item in app.markdown)
    (c.root/'.env').unlink(); b.pids.clear(); b.owned.clear(); app.run()
    assert app.button(key='collector_start').disabled
    assert any('Chế độ Trực tiếp cần khóa API riêng' in item.value for item in app.caption)


@pytest.mark.parametrize('ui_reaps_first',[True,False])
def test_explicit_stop_clears_previous_error_in_both_cleanup_orders(setup,monkeypatch,ui_reaps_first):
    c,b=setup;c.start()
    c.status_file.write_text('{"state":"error"}',encoding='utf-8')
    finish=c._finish_stop
    monkeypatch.setattr(c,'_finish_stop',lambda pid:None)
    def obey(root,pid,stop):
        if stop.exists():b.pids.discard(pid);b.owned.discard(pid)
        return pid in b.pids
    monkeypatch.setattr(b,'alive',obey)
    c.stop()
    assert c._user_stop_pid()==321
    if ui_reaps_first:
        assert c.status()['state']=='Đã dừng'
        finish(321)
    else:
        finish(321)
    assert c.status()['state']=='Đã dừng'
    assert not c.pid_file.exists() and not c.error_file.exists() and not c.user_stop_file.exists()


def test_real_subprocess_with_fake_sdk_stops_and_flushes(setup):
    c,_=setup
    class FakeChildPlatform(Platform):
        def configured(self,root): return True
        def inventory(self,root,stop=None):
            return {p.pid for p in self.children if p.poll() is None}
        def spawn(self,root,raw,stop,status):
            p=subprocess.Popen([sys.executable,str(ROOT/'tests/fake_collector_process.py'),
                str(raw),str(stop),str(status)],cwd=ROOT,stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW if sys.platform=='win32' else 0)
            self.children.append(p); return p.pid
        def alive(self,root,pid,stop): return pid in self.inventory(root,stop)
    backend=FakeChildPlatform();backend.children=[];c.backend=backend
    try:
        c.start(); c.start()
        deadline=time.monotonic()+15
        while c._state()!='running' and time.monotonic()<deadline: time.sleep(.05)
        assert c._state()=='running' and len(backend.children)==1
        c.stop(); assert c.stop_file.exists()
        backend.children[0].wait(timeout=15)
        deadline=time.monotonic()+2
        while c.pid_file.exists() and time.monotonic()<deadline: time.sleep(.05)
        assert not c.pid_file.exists() and c.status()['state']=='Đã dừng'
        with closing(sqlite3.connect(c.root/'data/raw_v3.db')) as conn:
            assert conn.execute('SELECT count(*) FROM raw_messages').fetchone()[0]>0
            assert conn.execute("SELECT count(*) FROM collector_log WHERE event='stopped'").fetchone()[0]==1
    finally:
        for process in backend.children:
            if process.poll() is None: process.kill();process.wait(timeout=5)
