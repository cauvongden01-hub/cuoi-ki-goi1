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
    assert any('class="hct-source-pill mock"' in text.value and TEXT['source'] in text.value for text in app.markdown)
    assert len(app.tabs[0].dataframe[0].value) >= 1
    assert len(app.tabs[2].dataframe[0].value) == 4
    layout = next(element for element in app.get("flex_container") if element.proto.id.endswith("market_layout"))
    left, right = layout.children[0].children.values()
    assert len(left.metric) == 4 and not right.metric
    assert len(left.select_slider) == 1 and len(left.dataframe) >= 1
    assert any(element.proto.id.endswith("score_distribution") for element in right.get("plotly_chart"))
    assert any(button.key == "continue_1" for button in right.button)
    assert not app.tabs[0].get("image")  # Artwork belongs to the compact app header.
    assert hashlib.sha256(demo_run["db"].read_bytes()).digest() == before
    app.selectbox[0].select("2026-11-03").run()
    assert not app.exception and not app.error
    app.select_slider[0].set_value("13:30").run()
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
    app.selectbox(key="detail_symbol").select("ZAA").run()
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
        conn.execute("UPDATE book_events SET event_ts='2026-11-06 13:00:00' WHERE trading_date='2026-11-06'")
    monkeypatch.setattr(timeutil, "now_vietnam", lambda: datetime(2026, 11, 6, 14, 0, tzinfo=timezone(timedelta(hours=7))))
    app = run_app(path, monkeypatch)
    assert not app.exception and not app.error
    assert TEXT["stale"] in [warning.value for warning in app.warning]


def test_observation_moment_updates_real_table_cards_and_distribution(demo_run, monkeypatch):
    from hct.config import load_config
    app = run_app(demo_run["db"], monkeypatch)
    slots = load_config()["model"]["observation_slots"]
    assert app.select_slider(key="moment").options == slots
    app.select_slider(key="moment").set_value("13:30").run()
    assert not app.exception and not app.error
    day = app.selectbox(key="session_day").value
    with closing(sqlite3.connect(demo_run["db"])) as conn:
        rows = conn.execute("SELECT symbol,side,s,band,alert FROM scores WHERE trading_date=? AND slot=? AND status='OK' ORDER BY s DESC,symbol", (day,"13:30")).fetchall()
    frame = app.tabs[0].dataframe[0].value
    assert frame["Mã"].tolist() == [row[0] for row in rows]
    expected = [sum(row[1]=="CEIL" for row in rows),sum(row[1]=="FLOOR" for row in rows),sum(row[3]=="MONG" for row in rows),sum(row[4] for row in rows)]
    assert [int(metric.value) for metric in app.tabs[0].metric[:4]] == expected
    chart = next(p for p in app.get("plotly_chart") if p.proto.id.endswith("score_distribution"))
    assert sum(len(trace["x"]) for trace in json.loads(chart.proto.spec)["data"] if trace['type']=='histogram') == len(frame)


def test_filters_apply_together_and_empty_result(demo_run,monkeypatch):
    from hct.config import load_config
    slots = load_config()["model"]["observation_slots"]
    with closing(sqlite3.connect(demo_run["db"])) as conn:
        day,slot,side,band,symbol = conn.execute("SELECT trading_date,slot,side,band,symbol FROM scores WHERE status='OK' AND alert=1 AND slot IN (" + ",".join("?" for _ in slots) + ") ORDER BY trading_date DESC,s DESC LIMIT 1", slots).fetchone()
    app=run_app(demo_run["db"],monkeypatch)
    app.selectbox(key="session_day").select(day).run()
    app.select_slider(key="moment").set_value(slot).run()
    app.selectbox(key="side_filter").select(side).run()
    app.selectbox(key="band_filter").select(band).run()
    app.checkbox(key="alerts_filter").check().run()
    app.text_input(key="symbol_search").set_value(symbol).run()
    assert not app.exception and not app.error
    assert app.tabs[0].dataframe[0].value["Mã"].tolist()==[symbol]
    app.text_input(key="symbol_search").set_value("NO-SUCH-SYMBOL").run()
    assert not any(element.key and element.key.startswith('market_table_') for element in app.tabs[0].dataframe)
    assert TEXT["filter_empty"] in [i.value for i in app.info]


@pytest.mark.parametrize('selection_type',['row','cell'])
def test_dataframe_row_selection_opens_exact_symbol(demo_run,monkeypatch,selection_type):
    app=run_app(demo_run["db"],monkeypatch)
    frame=app.tabs[0].dataframe[0]
    index=min(1,len(frame.value)-1)
    target=frame.value.iloc[index]["Mã"]
    # AppTest has no dataframe.click API. Send the same native widget state
    # as the browser's single-row selection, exercising the real callback.
    states=app._tree.get_widget_states()
    widget=next((w for w in states.widgets if w.id==frame.proto.id),None)
    if widget is None:
        widget=states.widgets.add(id=frame.proto.id)
    widget.string_value=json.dumps({"selection":{"rows":[index] if selection_type=='row' else [],"columns":[],"cells":[[index,'Mã']] if selection_type=='cell' else []}})
    app._run(states)
    assert not app.exception and not app.error
    assert app.session_state["chapter"]==TABS[1]
    assert app.selectbox(key="detail_symbol").value==target
    assert app.multiselect(key="compare_symbols").value==[target]


def test_play_stop_advances_without_blocking(demo_run,monkeypatch):
    from hct.config import load_config
    slots=load_config()["model"]["observation_slots"]
    app=run_app(demo_run["db"],monkeypatch)
    app.button(key="play").click().run()
    assert app.session_state["playing"] and app.select_slider(key="moment").value==slots[0]
    app.session_state["next_tick"]=0
    app.run()
    assert app.select_slider(key="moment").value==slots[1]
    app.button(key="stop").click().run()
    app.session_state["next_tick"]=0
    app.run()
    assert not app.session_state["playing"] and app.select_slider(key="moment").value==slots[1]
    assert not app.exception and not app.error


def test_weight_sandbox_preserves_official_scores_results_and_db(demo_run,monkeypatch):
    import pandas as pd
    before=hashlib.sha256(demo_run["db"].read_bytes()).digest()
    app=run_app(demo_run["db"],monkeypatch)
    official=app.tabs[0].dataframe[0].value.copy()
    comparison=app.tabs[2].dataframe[0].value.copy()
    app.slider(key="weight_r").set_value(1.0).run()
    app.slider(key="weight_t").set_value(0.0).run()
    app.slider(key="weight_d").set_value(0.0).run()
    assert not app.exception and not app.error
    pd.testing.assert_frame_equal(app.tabs[0].dataframe[0].value,official)
    pd.testing.assert_frame_equal(app.tabs[2].dataframe[0].value,comparison)
    preview=next(f.value for f in app.tabs[0].dataframe if TEXT["preview_s"] in f.value.columns)
    with closing(sqlite3.connect(demo_run["db"])) as conn:
        expected=dict(conn.execute("SELECT symbol,100*f_r FROM scores WHERE trading_date=? AND slot=? AND status='OK'",(app.selectbox(key="session_day").value,app.select_slider(key="moment").value)))
    assert preview[TEXT["preview_s"]].tolist()==pytest.approx([expected[s] for s in preview["Mã"]])
    assert before==hashlib.sha256(demo_run["db"].read_bytes()).digest()
    assert any(TEXT["experiment_notice"]==w.value for w in app.warning)


def test_three_symbol_comparison_and_group_selector(demo_run,monkeypatch):
    app=run_app(demo_run["db"],monkeypatch)
    symbols=app.selectbox(key="detail_symbol").options[:3]
    app.multiselect(key="compare_symbols").set_value(symbols).run()
    chart=next(p for p in app.get("plotly_chart") if p.proto.id.endswith("symbol_comparison"))
    traces=json.loads(chart.proto.spec)["data"]
    assert [trace["name"] for trace in traces]==symbols
    assert all(trace["connectgaps"] is False and "customdata" in trace for trace in traces)
    small=next(name for name,rows in demo_run["summary"]["groups"].items() if name!="all" and rows[0]["n_events"]<20)
    app.selectbox(key="validation_scope").select(small).run()
    assert not app.exception and not app.error
    assert all(value==TEXT["small"] for value in app.tabs[2].dataframe[0].value["AUC"])


def test_footer_neutral_labels_and_cache_on_filter(demo_run,monkeypatch):
    app=run_app(demo_run["db"],monkeypatch)
    for tab in app.tabs:
        assert any(TEXT["disclaimer"] in text.value for text in tab.markdown)
    frame=app.tabs[0].dataframe[0].value
    assert not frame["Mức"].str.contains("Dễ thoát",na=False).any()
    # Warm the cache with the stable WAL/file signature, then forbid DB reads.
    app.run()
    def forbidden(*args,**kwargs):
        raise AssertionError("Repeated filter must use cached database reads")
    monkeypatch.setattr(sqlite3,"connect",forbidden)
    app.text_input(key="symbol_search").set_value("Z").run()
    assert not app.exception and not app.error


def test_journey_navigation_preserves_filters_and_official_data(demo_run, monkeypatch):
    import pandas as pd
    from hct.app.queries import session_dates
    app = run_app(demo_run["db"], monkeypatch)
    day=session_dates(demo_run['db'])[0]
    app.selectbox(key='session_day').select(day).run()
    app.selectbox(key="side_filter").select("CEIL").run()
    official = app.tabs[0].dataframe[0].value.copy()
    moment = app.select_slider(key="moment").value
    symbol=app.selectbox(key='detail_symbol').value
    app.button(key="continue_1").click().run()
    assert app.session_state["chapter"] == TABS[1]
    assert app.selectbox(key='session_day').value==day
    assert app.selectbox(key='detail_symbol').value==symbol
    app.button(key="continue_2").click().run()
    assert app.session_state["chapter"] == TABS[2]
    assert app.selectbox(key='session_day').value==day
    assert app.selectbox(key='detail_symbol').value==symbol
    app.button(key="nav_0").click().run()
    assert app.session_state["chapter"] == TABS[0]
    assert app.selectbox(key="side_filter").value == "CEIL"
    assert app.select_slider(key="moment").value == moment
    pd.testing.assert_frame_equal(app.tabs[0].dataframe[0].value, official)
    assert not app.exception and not app.error


@pytest.mark.parametrize("with_artwork", [False, True])
def test_local_artwork_is_decorative_and_missing_images_leave_no_banner(tmp_path, monkeypatch, with_artwork):
    import base64
    from hct.app import artwork
    monkeypatch.setattr(artwork, "ASSET_DIR", tmp_path)
    if with_artwork:
        # A real one-pixel PNG exercises embedding without copying market data.
        png = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aFooAAAAASUVORK5CYII=")
        for name in artwork.ARTWORK.values():
            (tmp_path / (name + ".png")).write_bytes(png)
    app = AppTest.from_string('from hct.app.theme import apply_theme\nfrom hct.app.main import heading, hero, journey\napply_theme()\nhero()\nheading(1, "Bức tranh thị trường")\njourney(1)').run()
    assert not app.exception and not app.error
    header = next(text.value for text in app.markdown if '<div class="hct-chapter' in text.value)
    images = app.get("image")
    assert not images  # Decorative backgrounds cannot overlay native controls.
    assert any('.st-key-hero_shell:before{background-image:url(data:image/png' in text.value for text in app.markdown)==with_artwork
    assert any('class="hct-journey-art"' in text.value for text in app.markdown) == with_artwork
    assert any('class="hct-journey-ribbon"' in text.value for text in app.markdown) == with_artwork
    assert app.button(key="continue_1") is not None
    assert any("opacity:.2;pointer-events:none" in text.value for text in app.markdown) == with_artwork
