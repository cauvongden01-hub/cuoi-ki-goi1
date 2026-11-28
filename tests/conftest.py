"""One complete offline demo shared by analytics and UI acceptance tests."""
import json
import os
from pathlib import Path
import subprocess
import sys
import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def isolate_collector_ui(monkeypatch,tmp_path):
    # Existing AppTests must never inspect project dotenv or real OS collectors.
    from hct.app import collector_panel
    from hct.app.collector_control import Controller
    from hct.timeutil import parse_ts
    class Offline:
        def inventory(self,*args): return set()
        def configured(self,*args): return False
    monkeypatch.setattr(collector_panel,'Controller',lambda:Controller(
        tmp_path,Offline(),lambda:parse_ts('2026-11-24 10:00:00')))


@pytest.fixture(scope="session")
def demo_run(tmp_path_factory):
    directory = tmp_path_factory.mktemp("demo")
    raw, db, out = directory / "raw.db", directory / "hct.db", directory / "out"
    command = [sys.executable, "-m", "hct", "demo", "--raw", str(raw), "--db", str(db), "--out", str(out)]
    result = subprocess.run(command, cwd=ROOT, capture_output=True, encoding="utf-8", check=True,
                            env={**os.environ, "PYTHONUTF8": "1"})
    summary = json.loads((out / "summary.json").read_text(encoding="utf-8"))
    return {"raw": raw, "db": db, "out": out, "summary": summary, "command": command, "stdout": result.stdout}
