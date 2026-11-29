"""Distribution checks use generated fixtures only; no credentials are read."""
import json
from pathlib import Path
import sqlite3
import subprocess
import sys

import pytest
from tools.audit_secrets import audit
from tools.compact_db import compact
from tools.make_submission import payload

ROOT = Path(__file__).resolve().parents[1]


def test_audit_reports_only_locations_and_never_opens_env(tmp_path, monkeypatch):
    env = tmp_path / '.env'
    env.touch()
    original = Path.read_text
    def guarded(path, *args, **kwargs):
        assert path != env, 'Must not open .env'
        return original(path, *args, **kwargs)
    monkeypatch.setattr(Path, 'read_text', guarded)
    # Deliberately generated dummy probe, never a usable credential.
    value = ''.join(chr(n) for n in range(65, 91)) + '9876543210'
    (tmp_path / 'sample.py').write_text('password = ' + repr(value), encoding='utf-8')
    result = audit(tmp_path)
    assert result['status'] == 'FAIL'
    assert value not in json.dumps(result)
    assert {row['location'] for row in result['issues']} == {'.env', 'sample.py:1'}
    command = subprocess.run([sys.executable, str(ROOT / 'tools/audit_secrets.py'), str(tmp_path)],
                             capture_output=True, encoding='utf-8')
    assert command.returncode == 1 and value not in command.stdout and value not in command.stderr


def test_audit_raw_and_empty_template(tmp_path):
    (tmp_path / '.env.example').write_text('SSI_API_KEY=\nSSI_API_SECRET=\n', encoding='utf-8')
    assert audit(tmp_path)['status'] == 'PASS'
    probe = tmp_path / 'settings.yaml'
    value = ''.join(chr(n) for n in range(65, 91)) + '9876543210'
    probe.write_text('password: ' + value, encoding='utf-8')
    assert audit(tmp_path)['status'] == 'FAIL'
    probe.unlink()
    (tmp_path / 'raw_v3.db').touch()
    assert audit(tmp_path)['issues'][0]['reason'] == 'raw-database'


def test_audit_history_detects_past_probe_without_printing_it(tmp_path):
    value = ''.join(chr(n) for n in range(65, 91)) + '9876543210'
    def git(*args):
        return subprocess.run(['git', '-c', f'safe.directory={tmp_path.as_posix()}', *args],
                              cwd=tmp_path, capture_output=True, check=True)
    git('init')
    path = tmp_path / 'old.py'
    path.write_text('token = ' + repr(value), encoding='utf-8')
    git('add', 'old.py')
    git('-c', 'user.name=Distribution Test', '-c', 'user.email=test@localhost', 'commit', '-m', 'probe')
    path.write_text('# removed\n', encoding='utf-8')
    result = audit(tmp_path)
    assert any(item['location'].startswith('git:') for item in result['issues'])
    assert value not in json.dumps(result)


def test_compact_preserves_ui_tables_and_every_cutoff(tmp_path):
    from hct.db import init_db
    source, target = tmp_path / 'full.db', tmp_path / 'demo.db'
    init_db(source)
    with sqlite3.connect(source) as conn:
        for raw_id, symbol, timestamp in [(1, 'AAA', '09:15'), (2, 'BBB', '09:15'), (3, 'BBB', '09:16')]:
            conn.execute('INSERT INTO book_events(raw_id,symbol,trading_date,event_ts,ceiling,floor,ref) VALUES (?,?,?,?,110,90,100)',
                         (raw_id, symbol, '2026-11-17', timestamp))
        conn.execute("INSERT INTO data_quality VALUES ('2026-11-17','accepted',3)")
        conn.execute("INSERT INTO rejected_messages VALUES (99,'duplicate','duplicate')")
    before = source.read_bytes()
    assert compact(source, target)['verified']
    assert source.read_bytes() == before
    with sqlite3.connect(target) as conn:
        assert conn.execute('SELECT COUNT(*) FROM book_events').fetchone()[0] == 2
        assert conn.execute('SELECT value FROM data_quality').fetchone()[0] == 3
        assert conn.execute('SELECT MAX(event_ts) FROM book_events WHERE event_ts<=?', ('09:15',)).fetchone()[0] == '09:15'
    with pytest.raises(ValueError):
        compact(source, source)


def test_packaging_excludes_runtime_files(tmp_path):
    for relative in ('data/hct_demo.db', 'data/raw_v3.db', '.env', '.env.example',
                     'out/official_real_20261117_23_01/summary.json', 'out/ui_check/shot.png',
                     'hct/cli.py', 'hct/__pycache__/cli.pyc', 'run.bat'):
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()
    names = {p.as_posix() for p in payload(tmp_path)}
    assert {'.env.example', 'data/hct_demo.db', 'hct/cli.py', 'run.bat'} <= names
    assert not {'.env', 'data/raw_v3.db', 'out/ui_check/shot.png', 'hct/__pycache__/cli.pyc'} & names


def test_demo_defaults_cannot_overwrite_real_databases(monkeypatch, tmp_path):
    import hct.cli as cli
    from tools import reproduce_mock
    monkeypatch.chdir(tmp_path)
    seen = []
    def fake_demo(raw, db, out, config):
        seen.extend([raw, db, out])
        out.mkdir(parents=True)
        return {'source': 'mock', 'conclusion': 'ok'}
    monkeypatch.setattr(cli, 'demo', fake_demo)
    monkeypatch.setattr(reproduce_mock, 'check_golden', lambda *args: {'golden': 'PASS'})
    assert cli.main(['demo']) == 0
    assert seen == [Path('out/mock/raw.db'), Path('out/mock/hct.db'), Path('out/mock/results')]
