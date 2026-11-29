"""Non-GUI launch smoke test, without collector or credentials."""
import argparse
import os
from pathlib import Path
import sqlite3
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--db', type=Path, required=True)
    args = parser.parse_args()
    os.environ['HCT_DB'] = str(args.db.resolve())
    with sqlite3.connect(args.db.resolve().as_uri() + '?mode=ro', uri=True) as conn:
        dates = [row[0] for row in conn.execute('SELECT DISTINCT trading_date FROM scores ORDER BY trading_date')]
        assert dates == ['2026-11-17', '2026-11-18', '2026-11-19', '2026-11-20', '2026-11-23'], dates
        assert conn.execute('SELECT COUNT(*) FROM observations').fetchone()[0] > 0
        assert conn.execute('SELECT COUNT(*) FROM eval_results').fetchone()[0] > 0
    from streamlit.testing.v1 import AppTest
    app = AppTest.from_file(str(ROOT / 'hct/app/main.py')).run(timeout=90)
    assert not app.exception, 'Giao diện không khởi động được.'
    print('PASS: giao diện độc lập, đủ 5 phiên, không cần raw_v3.db hoặc khóa.')


if __name__ == '__main__':
    main()
