"""Compact live controls, real gating with process doubles, no real keys/API."""
import pytest
from hct.db import init_db
from hct.timeutil import parse_ts
from hct.app.strings_vi import TEXT
from hct.app.help_texts import HELP
from tests.test_collector_control import setup
from tests.test_ui_live import open_app


@pytest.mark.parametrize('case,start,stop,reason',[
    ('stopped',True,False,''),('running',False,True,''),
    ('missing',False,False,'Máy này chưa cấu hình khóa'),
    ('outside',False,False,'Ngoài giờ giao dịch'),
    ('external',False,False,'Đã có bộ thu khác'),
    ('error',True,False,'Không thể thu thập'),
])
def test_live_toolbar_real_gates_and_clean_copy(setup,tmp_path,monkeypatch,case,start,stop,reason):
    from hct.app import collector_panel
    controller,backend=setup
    if case=='running': controller.start()
    if case=='missing': (controller.root/'.env').unlink()
    if case=='outside': controller.clock=lambda:parse_ts('2026-11-24 15:01:00')
    if case=='external': backend.pids.add(987)
    if case=='error':
        controller.data.mkdir(exist_ok=True)
        controller.status_file.write_text('{"state":"error","detail":"FAKE-SENSITIVE-DO-NOT-DISPLAY"}',encoding='utf-8')
        controller.error_file.touch()
    monkeypatch.setattr(collector_panel,'Controller',lambda:controller)
    app=open_app(init_db(tmp_path/'view.db'),monkeypatch,controller.clock())
    assert not app.exception and not app.error
    assert app.button(key='collector_start').label=='Bật'
    assert app.button(key='collector_stop').label=='Tắt'
    assert app.button(key='collector_start').disabled==(not start)
    assert app.button(key='collector_stop').disabled==(not stop)
    assert not (start and stop)
    assert app.button(key='collector_start').proto.help==HELP['collector_start']
    assert app.button(key='collector_stop').proto.help==HELP['collector_stop']
    assert not any(b.key in ('collector_start','collector_stop') for b in app.sidebar.button)
    assert not any('Thu thập dữ liệu' in m.value or 'Collector ·' in m.value for m in app.sidebar.markdown)
    assert app.selectbox(key='session_day').proto.help==HELP['live_date']
    assert sum('hct-transport-live' in m.value for m in app.markdown)==1
    assert not any('Trực tiếp, cập nhật lúc' in c.value for c in app.caption)
    if reason: assert any(reason in c.value for c in app.caption)
    text=' '.join(e.value for kind in ('caption','markdown','info','warning','error') for e in app.get(kind))
    assert 'FAKE-SENSITIVE' not in text and str(tmp_path) not in text
    assert ('Bấm Bật ở thanh phía trên' in text)==(case=='stopped')
    app.button(key='nav_1').click().run()
    assert not app.exception and not app.error
    assert any(TEXT['live_empty'] in item.value for item in app.info)
    assert app.button(key='collector_start').label=='Bật'
    app.button_group(key='view_mode').set_value(TEXT['replay_mode']).run()
    assert not app.exception and not app.error
    assert not any(b.key in ('collector_start','collector_stop') for b in app.button)


def test_toolbar_start_stop_use_existing_controller(setup,tmp_path,monkeypatch):
    import time
    from hct.app import collector_panel
    controller,backend=setup
    monkeypatch.setattr(collector_panel,'Controller',lambda:controller)
    app=open_app(init_db(tmp_path/'view.db'),monkeypatch,controller.clock())
    app.button(key='collector_start').click().run()
    assert len(backend.launches)==1
    assert app.button(key='collector_start').disabled and not app.button(key='collector_stop').disabled
    def obey(root,pid,stop):
        if stop.exists(): backend.pids.discard(pid);backend.owned.discard(pid)
        return pid in backend.pids
    monkeypatch.setattr(backend,'alive',obey)
    app.button(key='collector_stop').click().run()
    deadline=time.monotonic()+2
    while controller.pid_file.exists() and time.monotonic()<deadline: time.sleep(.01)
    app.run()
    assert not app.exception and not app.error and not controller.pid_file.exists()
    assert not app.button(key='collector_start').disabled and app.button(key='collector_stop').disabled
