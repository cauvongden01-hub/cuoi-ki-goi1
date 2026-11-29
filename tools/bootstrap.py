"""One-command offline viewer setup. Never opens credential files."""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import venv

ROOT = Path(__file__).resolve().parents[1]


def main(argv=None):
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true', help='Kiểm tra giao diện không mở trình duyệt.')
    parser.add_argument('--current-env', action='store_true', help='Dùng môi trường hiện tại để kiểm tra gói.')
    args = parser.parse_args(argv)
    if not (3, 12) <= sys.version_info[:2] <= (3, 13):
        print('Cần Python 3.12–3.13 (khuyên dùng 3.13). Hãy cài từ python.org rồi chạy lại.')
        return 1
    os.chdir(ROOT)
    interpreter = Path(sys.executable)
    if args.current_env and not args.check:
        parser.error('--current-env chỉ dùng cùng --check để kiểm tra gói.')
    if not args.current_env:
        folder = ROOT / '.venv'
        interpreter = folder / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
        if not interpreter.exists():
            print('Đang tạo môi trường riêng cho LimitLock…', flush=True)
            venv.EnvBuilder(with_pip=True).create(folder)
        requirement = ROOT / 'requirements.txt'
        stamp = folder / '.limitlock-ready'
        signature = hashlib.sha256(requirement.read_bytes() + str(sys.version_info[:2]).encode()).hexdigest()
        if not stamp.exists() or stamp.read_text(encoding='utf-8').strip() != signature:
            print('Đang cài thư viện lần đầu; cần Internet. Các lần sau sẽ bỏ qua bước này.', flush=True)
            result = subprocess.run([str(interpreter), '-m', 'pip', 'install', '-r', str(requirement)])
            if result.returncode:
                print('Chưa cài xong thư viện. Kiểm tra Internet rồi chạy lại; không cần cấu hình khóa.')
                return 1
            stamp.write_text(signature, encoding='utf-8')
    database = ROOT / 'data/hct_demo.db'
    if not database.exists():
        database = ROOT / 'data/hct.db'
    if not database.exists():
        print('Thiếu dữ liệu giao diện. Hãy giải nén lại toàn bộ gói, gồm thư mục data.')
        return 1
    environment = os.environ.copy()
    environment['HCT_DB'] = str(database)
    environment['PYTHONUTF8'] = '1'
    if args.check:
        command = [str(interpreter), str(ROOT / 'tools/check_submission.py'), '--db', str(database)]
    else:
        print('Đang mở LimitLock. Nếu trình duyệt chưa mở, vào http://localhost:8501', flush=True)
        command = [str(interpreter), '-m', 'streamlit', 'run', str(ROOT / 'hct/app/main.py'),
                   '--server.port', '8501', '--server.headless', 'false', '--browser.gatherUsageStats', 'false']
    return subprocess.call(command, cwd=ROOT, env=environment)


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (OSError, ValueError):
        print('Không khởi động được. Hãy kiểm tra Python 3.12–3.13 và giải nén gói vào thư mục có quyền ghi.')
        raise SystemExit(1)
