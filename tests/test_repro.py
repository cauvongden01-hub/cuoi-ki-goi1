from contextlib import closing
import sqlite3
import subprocess
import os


def test_complete_demo_is_reproducible(demo_run):
    def snapshot():
        with closing(sqlite3.connect(demo_run["db"])) as conn:
            return {table: conn.execute(f"SELECT * FROM {table} ORDER BY 1,2,3,4").fetchall()
                    for table in ("scores", "observations", "eval_results")}
    before = snapshot()
    result = subprocess.run(demo_run["command"], capture_output=True, encoding="utf-8",
                            env={**os.environ, "PYTHONUTF8": "1"})
    assert result.returncode == 0, result.stderr
    assert snapshot() == before
