"""AC-6: actual Streamlit AppTest against simulated SQLite and edge states."""
from contextlib import closing
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3
from datetime import datetime, timedelta, timezone
import pytest

import streamlit as st
from streamlit.testing.v1 import AppTest
from hct.app.strings_vi import TEXT, TABS
from hct.db import init_db

APP = Path(__file__).resolve().parents[1] / "hct/app/main.py"


def run_app(path, monkeypatch):
    monkeypatch.setenv("HCT_DB", str(path))
    st.cache_data.clear()
    return AppTest.from_file(str(APP), default_timeout=45).run()


def test_three_tabs_and_simulation_data(demo_run, monkeypatch):
    before = hashlib.sha256(demo_run["db"].read_bytes()).digest()
    app = run_app(demo_run["db"], monkeypatch)
    assert not app.exception and not app.error
    assert [tab.label for tab in app.tabs] == list(TABS)
    assert any(TEXT["source"] == warning.value for warning in app.warning)
    assert len(app.tabs[0].dataframe[0].value) >= 1
    assert len(app.tabs[2].dataframe[0].value) == 4
    assert hashlib.sha256(demo_run["db"].read_bytes()).digest() == before
    app.selectbox[0].select("2026-11-03").run()
    assert not app.exception and not app.error
    app.select_slider[0].set_value("10:22").run()
    assert not app.exception and not app.error
    app.button[0].click().run()
    assert not app.exception


def test_missing_database(tmp_path, monkeypatch):
    path = tmp_path / "missing.db"
    app = run_app(path, monkeypatch)
    assert not app.exception and not app.error
    assert TEXT["missing"] in [info.value for info in app.info]
    assert not path.exists()


def test_empty_database(tmp_path, monkeypatch):
    path = init_db(tmp_path / "empty.db")
    app = run_app(path, monkeypatch)
    assert not app.exception and not app.error
    assert TEXT["empty"] in [info.value for info in app.info]


@pytest.mark.parametrize("operation", ["DROP TABLE models", "DELETE FROM models"])
def test_missing_models_keeps_queue_and_duration(demo_run, tmp_path, monkeypatch, operation):
    path = tmp_path / "no_model.db"
    shutil.copy2(demo_run["db"], path)
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.execute(operation)
    app = run_app(path, monkeypatch)
    assert not app.exception and not app.error
    assert TEXT["no_evaluate"] in [info.value for info in app.info]
    frame = app.tabs[0].dataframe[0].value
    assert not frame.empty and frame["Q"].notna().any() and frame["D (phút)"].notna().any()
    assert frame["S"].isna().all() and frame["R"].isna().all() and frame["T"].isna().all()


def test_small_and_single_class_results(demo_run, tmp_path, monkeypatch):
    path = tmp_path / "small.db"
    shutil.copy2(demo_run["db"], path)
    with closing(sqlite3.connect(path)) as conn, conn:
        params = json.loads(conn.execute("SELECT params_json FROM models").fetchone()[0])
        for row in params["evaluation"]["groups"]["all"]:
            row.update(auc=None, brier=None, ci_low=None, ci_high=None, note="chua_ket_luan", n_events=4)
        params["evaluation"]["groups"]["all"][0]["note"] = "khong_tinh_duoc"
        conn.execute("UPDATE models SET params_json=?", (json.dumps(params, ensure_ascii=False),))
    app = run_app(path, monkeypatch)
    assert not app.exception and not app.error
    values = app.tabs[2].dataframe[0].value["AUC"].tolist()
    assert TEXT["one_class"] in values and TEXT["small"] in values


def test_query_failure_sanitized(tmp_path, monkeypatch):
    path = tmp_path / "broken.db"
    path.write_bytes(b"this is not a sqlite file")
    app = run_app(path, monkeypatch)
    assert not app.exception
    assert [error.value for error in app.error] == [TEXT["error"]]
    assert str(path) not in app.error[0].value


def test_symbol_without_limit(demo_run, tmp_path, monkeypatch):
    path = tmp_path / "none.db"
    shutil.copy2(demo_run["db"], path)
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.execute("UPDATE grid_states SET state='NONE',q=NULL WHERE symbol='ZAA'")
    app = run_app(path, monkeypatch)
    app.selectbox[-1].select("ZAA").run()
    assert not app.exception and not app.error
    assert TEXT["no_limit"] in [info.value for info in app.info]


def test_model_without_evaluation(demo_run, tmp_path, monkeypatch):
    path = tmp_path / "not_evaluated.db"
    shutil.copy2(demo_run["db"], path)
    with closing(sqlite3.connect(path)) as conn, conn:
        params = json.loads(conn.execute("SELECT params_json FROM models").fetchone()[0])
        params.pop("evaluation")
        conn.execute("UPDATE models SET params_json=?", (json.dumps(params, ensure_ascii=False),))
    app = run_app(path, monkeypatch)
    assert not app.exception and not app.error
    assert TEXT["no_evaluate"] in [info.value for info in app.info]


def test_stale_data_banner(demo_run, tmp_path, monkeypatch):
    from hct import timeutil
    path = tmp_path / "stale.db"
    shutil.copy2(demo_run["db"], path)
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.execute("UPDATE book_events SET recv_ts='2026-11-06 13:00:00.000' WHERE trading_date='2026-11-06'")
    monkeypatch.setattr(timeutil, "now_vietnam", lambda: datetime(2026, 11, 6, 14, 0, tzinfo=timezone(timedelta(hours=7))))
    app = run_app(path, monkeypatch)
    assert not app.exception and not app.error
    assert TEXT["stale"] in [warning.value for warning in app.warning]
