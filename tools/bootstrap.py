"""One-command offline viewer setup. Never opens credential files."""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import venv
import uuid

ROOT = Path(__file__).resolve().parents[1]


def prepare_environment(root):
    root = Path(root).resolve()
    folder = root / '.venv'
    interpreter = folder / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
    usable = False
    if interpreter.is_file():
        try:
            usable = subprocess.run([str(interpreter), '-c',
                'import sys,struct,venv,ensurepip; sys.exit(0 if (3,12)<=sys.version_info[:2]<=(3,13) and struct.calcsize(chr(80))==8 else 1)'],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20).returncode == 0
        except (OSError, subprocess.TimeoutExpired):
            pass
    if not usable:
        if folder.exists():
            # Verify both directory targets before a reversible directory move.
            backup = root / ('.venv-old-' + uuid.uuid4().hex[:8])
            if folder.is_symlink() or folder.resolve().parent != root or backup.resolve().parent != root:
                raise ValueError('Môi trường ảo phải nằm trong thư mục dự án.')
            folder.rename(backup)
            print('Môi trường cũ không phù hợp; đã giữ bản sao và sẽ tạo lại.', flush=True)
        print('Đang tạo môi trường riêng cho LimitLock…', flush=True)
        venv.EnvBuilder(with_pip=True).create(folder)
    return interpreter


def main(argv=None):
    os.environ['PYTHONUTF8'] = '1'
    os.environ.setdefault('PIP_CACHE_DIR', str(ROOT / '.runtime/pip-cache'))
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true', help='Kiểm tra giao diện không mở trình duyệt.')
    parser.add_argument('--current-env', action='store_true', help='Dùng môi trường hiện tại để kiểm tra gói.')
    parser.add_argument('--port', type=int, default=8501, help='Cổng giao diện, mặc định 8501.')
    parser.add_argument('--headless', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if not 1 <= args.port <= 65535:
        parser.error('Cổng phải nằm trong khoảng 1–65535.')
    if not (3, 12) <= sys.version_info[:2] <= (3, 13):
        print('Cần Python 3.12–3.13 (khuyên dùng 3.13). Hãy cài từ python.org rồi chạy lại.')
        return 1
    os.chdir(ROOT)
    interpreter = Path(sys.executable)
    if args.current_env and not args.check:
        parser.error('--current-env chỉ dùng cùng --check để kiểm tra gói.')
    if not args.current_env:
        folder = ROOT / '.venv'
        interpreter = prepare_environment(ROOT)
        requirement = ROOT / 'requirements.txt'
        stamp = folder / '.limitlock-ready'
        signature = hashlib.sha256(requirement.read_bytes() + str(sys.version_info[:2]).encode()).hexdigest()
        print('[2/3] Kiểm tra/cài thư viện từ requirements.txt. Thư viện đã có sẽ không cài lại.', flush=True)
        result = subprocess.run([str(interpreter), '-m', 'pip', 'install',
                                 '--disable-pip-version-check', '-r', str(requirement)])
        if result.returncode:
            print('Chưa cài xong thư viện. Kiểm tra Internet rồi chạy lại; không cần cấu hình khóa.')
            return 1
        stamp.write_text(signature, encoding='utf-8')
    database = ROOT / 'data/hct_demo.db'
    if not database.exists():
        database = ROOT / 'data/hct.db'
    if not database.exists():
        try:
            if __package__:
                from .download_demo import ensure_demo
            else:
                from download_demo import ensure_demo
            database = ensure_demo(ROOT)
        except (OSError, ValueError):
            print('Chưa tải được dữ liệu. Kiểm tra Internet rồi chạy lại, hoặc tải ZIP đầy đủ từ GitHub Releases.')
            return 1
    environment = os.environ.copy()
    environment['HCT_DB'] = str(database)
    environment['PYTHONUTF8'] = '1'
    if args.check:
        print('[3/3] Kiểm tra giao diện, không mở trình duyệt.', flush=True)
        command = [str(interpreter), str(ROOT / 'tools/check_submission.py'), '--db', str(database)]
    else:
        print(f'[3/3] Chạy Streamlit. Nếu trình duyệt chưa mở, vào http://localhost:{args.port}', flush=True)
        command = [str(interpreter), '-m', 'streamlit', 'run', str(ROOT / 'hct/app/main.py'),
                   '--server.port', str(args.port), '--server.headless', 'true' if args.headless else 'false', '--browser.gatherUsageStats', 'false']
    return subprocess.call(command, cwd=ROOT, env=environment)


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (OSError, ValueError):
        print('Không khởi động được. Hãy kiểm tra Python 3.12–3.13 và giải nén gói vào thư mục có quyền ghi.')
        raise SystemExit(1)
