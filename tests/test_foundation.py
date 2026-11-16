import sqlite3
from hct.config import load_config, load_env
from hct.db import init_db


def test_config_defaults_and_override(tmp_path):
    path = tmp_path / "config.yaml"
    path.write_text("features: {w_minutes: 3}", encoding="utf-8")
    cfg = load_config(path)
    assert cfg["features"] == {"w_minutes": 3, "vbar_days": 20, "vbar_min_days": 10}
    assert cfg["model"]["weights"] == [1/3]*3
    assert cfg["market"] == "HOSE"


def test_env_precedence(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("SSI_CONSUMER_ID", "existing")
    monkeypatch.delenv("SSI_CONSUMER_SECRET", raising=False)
    path = tmp_path / ".env"
    path.write_text('SSI_CONSUMER_ID=ignored\nSSI_CONSUMER_SECRET="sample-placeholder"\nUNRELATED=no\n')
    load_env(path)
    import os
    assert os.environ["SSI_CONSUMER_ID"] == "existing"
    assert os.environ["SSI_CONSUMER_SECRET"] == "sample-placeholder"
    assert capsys.readouterr() == ("", "")


def test_schemas(tmp_path):
    for kind, count in [("hct", 10), ("raw", 2)]:
        path = tmp_path / kind / "test.db"
        init_db(path, kind)
        init_db(path, kind)
        with sqlite3.connect(path) as db:
            tables = [r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
            assert len(tables) == count
            assert db.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
            for table in tables:
                assert db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == 0
