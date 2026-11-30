"""Submission audit: report locations ONLY; never open a .env file.

Heuristics are a safety net, not a proof that every possible secret is absent.
Binary market databases/images are not decoded as text. Git blobs are checked
without checkout; credential files are reported by path without reading them.
"""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import re
import subprocess
import sys

TEXT = {'.py', '.md', '.txt', '.json', '.jsonl', '.yaml', '.yml', '.toml', '.csv',
        '.ini', '.cfg', '.bat', '.sh', '.ps1', '.html', '.css', '.js', '.example', '.log'}
SKIP = {'.git', '.venv', '__pycache__', '.pytest_cache', 'node_modules'}
QUOTED = re.compile(r'''["']([A-Za-z0-9_+/=.!:-]{20,})["']''')
ASSIGN = re.compile(r'''(?i)(?:consumer(?:_id|_secret)?|secret|api[_-]?key|token|password|authorization)\s*["']?\s*[:=]\s*["']([^"'\r\n]+)["']''')
UNQUOTED = re.compile(r'''(?i)(?:consumer(?:_id|_secret)?|secret|api[_-]?key|token|password|authorization)\s*[:=]\s*([A-Za-z0-9_+/=.!:-]{20,})''')


def suspicious(text, *, python_source=False):
    found = []
    for number, line in enumerate(text.splitlines(), 1):
        candidates = [(match.group(1), True) for match in ASSIGN.finditer(line)]
        if not python_source:
            candidates += [(match.group(1), True) for match in UNQUOTED.finditer(line)]
        candidates += [(match.group(1), False) for match in QUOTED.finditer(line)]
        for value, credential in candidates:
            if value.lower().startswith('bearer '):
                value = value[7:]
            if not re.fullmatch(r'[A-Za-z0-9_+/=.!:-]+', value):
                continue
            low = value.lower()
            if any(word in low for word in ('fake', 'dummy', 'example', 'placeholder', 'dien-khoa', 'getenv', 'os.environ')):
                continue
            if len(value) < 20 or len(set(value)) < 8:
                continue
            # File hashes and content-addressed asset names are not credentials.
            if not credential and (re.fullmatch(r'[a-fA-F0-9]{40,128}', value) or
                                   any(word in line.lower() for word in ('sha256', 'hexdigest', 'checksum'))):
                continue
            entropy = -sum((n / len(value)) * math.log2(n / len(value)) for n in Counter(value).values())
            random_like = bool(re.fullmatch(r'[A-Za-z0-9_+/=-]+', value)) and any(c.isdigit() for c in value)
            if (credential and entropy >= 3.5) or (random_like and len(value) >= 32 and entropy >= 4.3):
                found.append(number)
                break
    return sorted(set(found))


def prohibited(path):
    name = Path(path).name.lower()
    if name == '.env' or (name.startswith('.env.') and name != '.env.example'):
        return 'credential-file'
    if (name.endswith(('.db', '.db-wal', '.db-shm', '.sqlite', '.sqlite3')) and
            ('raw' in name or name.endswith(('-wal', '-shm')))):
        return 'raw-database'
    return None


def git_history(root):
    root = Path(root).resolve()
    if not (root / '.git').exists():
        return [], 0
    command = ['git', '-c', f'safe.directory={root.as_posix()}']
    listing = subprocess.run(command + ['rev-list', '--objects', '--all'], cwd=root,
                             capture_output=True, check=True).stdout.decode('utf-8', errors='replace')
    issues, scanned = [], 0
    for entry in listing.splitlines():
        oid, separator, path = entry.partition(' ')
        if not separator:
            continue
        reason = prohibited(path)
        if reason:
            issues.append({'location': f'git:{oid[:12]}:{path}', 'reason': reason})
            continue  # Especially: do NOT read credential blobs.
        if Path(path).suffix.lower() not in TEXT:
            continue
        result = subprocess.run(command + ['cat-file', 'blob', oid], cwd=root, capture_output=True)
        if result.returncode:
            continue
        scanned += 1
        for line in suspicious(result.stdout.decode('utf-8', errors='replace'), python_source=Path(path).suffix == '.py'):
            issues.append({'location': f'git:{oid[:12]}:{path}:{line}', 'reason': 'possible-secret'})
    return issues, scanned


def audit(root, history_root=None):
    root = Path(root).resolve()
    issues, scanned = [], 0
    for path in sorted(root.rglob('*')):
        relative = path.relative_to(root)
        if any(part in SKIP for part in relative.parts) or not path.is_file():
            continue
        reason = prohibited(relative)
        if reason:
            issues.append({'location': relative.as_posix(), 'reason': reason})
            continue
        if path.suffix.lower() not in TEXT:
            continue
        scanned += 1
        for line in suspicious(path.read_text(encoding='utf-8-sig', errors='replace'), python_source=path.suffix == '.py'):
            issues.append({'location': f'{relative.as_posix()}:{line}', 'reason': 'possible-secret'})
    history_issues, historical = git_history(history_root or root)
    issues.extend(history_issues)
    return {'status': 'FAIL' if issues else 'PASS', 'text_files': scanned,
            'historical_blobs': historical, 'issues': issues}


def main(argv=None):
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description='Quét bí mật: chỉ in vị trí, không in giá trị.')
    parser.add_argument('root', type=Path)
    parser.add_argument('--git-root', type=Path)
    args = parser.parse_args(argv)
    try:
        result = audit(args.root, args.git_root)
    except (OSError, subprocess.SubprocessError):
        print('FAIL: không hoàn tất được việc quét; không đóng gói.')
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result['status'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
