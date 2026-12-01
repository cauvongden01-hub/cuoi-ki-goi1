"""Allowlisted, audited submission, validated after extraction; no credentials."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from audit_secrets import audit

ROOT_FILES = {'README.md', 'README_assets.md', 'AGENTS.md', 'requirements.txt',
              'config.yaml', '.env.example', '.gitignore', '.gitattributes', 'run.bat', 'run.sh',
              'requirements-dev.txt', 'HUONG_DAN.html', 'DOC_TOI_TRUOC.txt'}
TOOLS = {'gen_mock.py', 'make_fixtures.py', 'oracle.py', 'reference_pipeline.py',
         'audit_secrets.py', 'make_submission.py', 'compact_db.py', 'bootstrap.py',
         'check_submission.py', 'reproduce_mock.py', 'launch.ps1', 'build_guide.py'}
EXCLUDE_GLOBS = ('data/hct_live.db*',)


def payload(root):
    root = Path(root)
    selected = set()
    for name in ROOT_FILES:
        if (root / name).is_file():
            selected.add(Path(name))
    for folder in ('hct', 'tests', 'fixtures', 'docs', '.streamlit', 'assets/bg'):
        for path in (root / folder).rglob('*'):
            relative = path.relative_to(root)
            if not path.is_file() or any(p in ('__pycache__', '.pytest_cache', 'static', 'archive') for p in relative.parts):
                continue
            if path.suffix.lower() not in {'.py', '.md', '.json', '.jsonl', '.yaml', '.toml',
                                            '.png', '.jpg', '.jpeg', '.gif', '.woff', '.woff2', '.ttf', '.mp4', '.webm'}:
                continue
            if relative.as_posix() == 'hct/app/assets/bg.gif':
                continue  # canonical background is assets/bg/bg.gif
            selected.add(relative)
    selected.update(Path('tools') / name for name in TOOLS if (root / 'tools' / name).exists())
    database = Path('data/hct_demo.db') if (root / 'data/hct_demo.db').exists() else Path('data/hct.db')
    if not (root / database).is_file():
        raise ValueError('Thiếu DB giao diện; hãy tạo data/hct_demo.db trước.')
    if (root / database).stat().st_size > 200 * 1024 * 1024:
        raise ValueError('DB vượt 200 MB; hãy chạy tools/compact_db.py trước.')
    selected.add(database)
    official = root / 'out/official_real_20261117_23_01'
    if not (official / 'summary.json').is_file():
        raise ValueError('Thiếu kết quả kiểm chứng chính thức.')
    selected.update(p.relative_to(root) for p in official.iterdir() if p.is_file() and p.suffix in {'.csv', '.json', '.png', '.txt'})
    return sorted(p for p in selected if not any(p.match(pattern) for pattern in EXCLUDE_GLOBS))


def make_submission(name, output, *, root=ROOT):
    if not re.fullmatch(r'[A-Za-z0-9_-]+', name):
        raise ValueError('Tên gói chỉ dùng chữ không dấu, số, gạch dưới hoặc gạch ngang.')
    root, output = Path(root).resolve(), Path(output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    archive = output / f'{name}_LimitLock.zip'
    if archive.exists():
        raise ValueError('Gói đã tồn tại; đổi --name hoặc chuyển gói cũ đi trước.')
    from build_guide import build_guide
    build_guide(root)
    if not (root / 'DOC_TOI_TRUOC.txt').is_file():
        raise ValueError('Thiếu DOC_TOI_TRUOC.txt ở thư mục gốc.')
    files = payload(root)
    with tempfile.TemporaryDirectory(prefix='limitlock-stage-',dir=output) as temporary:
        stage = Path(temporary)
        for relative in files:
            target = stage / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(root / relative, target)
        result = audit(stage, history_root=root)
        (output / 'submission_audit.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
        if result['status'] != 'PASS':
            for issue in result['issues']:
                print(issue['location'], issue['reason'])
            raise ValueError('FAIL: audit phát hiện vị trí nghi vấn; dừng trước khi nén. Không sửa lịch sử Git.')
        with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as bundle:
            for relative in files:
                bundle.write(stage / relative, relative.as_posix())
    # Validate the ZIP, not the source tree. No raw DB, .env or .git is present.
    environment = os.environ.copy()
    environment.pop('HCT_DB', None)
    environment.pop('PYTHONPATH', None)
    environment['PYTHONUTF8'] = '1'
    validation = output / 'submission_validation.txt'
    try:
        with tempfile.TemporaryDirectory(prefix='limitlock-standalone-',dir=output) as temporary:
            extracted = Path(temporary)
            runtime_temp=extracted/'.runtime_tmp'
            runtime_temp.mkdir()
            environment.update(TEMP=str(runtime_temp),TMP=str(runtime_temp),SQLITE_TMPDIR=str(runtime_temp))
            with zipfile.ZipFile(archive) as bundle:
                bundle.extractall(extracted)
            with validation.open('w', encoding='utf-8', newline='\n') as log:
                for command in ([sys.executable, 'tools/bootstrap.py', '--check', '--current-env'],
                                [sys.executable, '-m', 'pytest', '-q', '-p', 'no:cacheprovider',
                                 '--basetemp',str(extracted/'.pytest_tmp')]):
                    completed = subprocess.run(command, cwd=extracted, env=environment,
                                               stdout=log, stderr=subprocess.STDOUT)
                    if completed.returncode:
                        raise ValueError('Kiểm tra gói độc lập thất bại; xem submission_validation.txt.')
    except BaseException:
        # A failed artifact is explicitly quarantined, never presented as ready.
        archive.rename(archive.with_suffix('.FAILED.zip'))
        raise
    manifest = {'archive': archive.name, 'bytes': archive.stat().st_size,
                'uncompressed_bytes': sum((root / p).stat().st_size for p in files),
                'files': [p.as_posix() for p in files], 'audit': result,
                'standalone_validation': 'PASS'}
    (output / 'submission_manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return manifest


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description='Đóng gói, quét bí mật, giải nén và chạy AppTest + pytest.')
    parser.add_argument('--name', required=True)
    parser.add_argument('--out', type=Path, default=ROOT / 'out/submission')
    args = parser.parse_args()
    try:
        make_submission(args.name, args.out)
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        parser.exit(1, str(error) + '\n')
