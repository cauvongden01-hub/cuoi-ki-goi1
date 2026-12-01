"""Missing-file regression: no credential file or SDK is needed or created."""
from hct.app.collector_control import Controller
from hct.app.collector_panel import MISSING_HELP
from hct.db import init_db
from hct.timeutil import parse_ts
from tests.test_ui_live import open_app
import pytest
from streamlit.testing.v1.errors import AppTestError


def test_no_dotenv_cannot_start_even_on_repeated_clicks(tmp_path, monkeypatch):
    from hct.app import collector_panel

    class NoCredentials:
        def inventory(self, *args): return set()
        def configured(self, *args): raise AssertionError('Must not inspect credentials')
        def spawn(self, *args): raise AssertionError('Must not launch a collector')

    now = parse_ts('2026-12-01 10:00:00')
    controller = Controller(tmp_path / 'machine', NoCredentials(), lambda: now)
    monkeypatch.setattr(collector_panel, 'Controller', lambda: controller)
    app = open_app(init_db(tmp_path / 'empty.db'), monkeypatch, now)
    assert not app.exception and not app.error
    assert any(MISSING_HELP == item.value for item in app.caption)
    assert app.button(key='collector_start').disabled
    for _ in range(2):
        # Disabled UI cannot be clicked, and a direct callback must also refuse.
        with pytest.raises(AppTestError, match='disabled'):
            app.button(key='collector_start').click()
        controller.start()
        app.run()
        assert not app.exception and not app.error
        assert controller.status()['state'] == 'Đã dừng'
        assert not controller.pid_file.exists()
    assert not (controller.root / '.env').exists()
    app.button_group(key='view_mode').set_value('Phát lại').run()
    assert not app.exception and not app.error
    assert not any(button.key == 'collector_start' for button in app.button)
