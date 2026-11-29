#!/usr/bin/env sh
set -eu
cd "$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
if command -v python3 >/dev/null 2>&1; then
    exec python3 tools/bootstrap.py "$@"
elif command -v python >/dev/null 2>&1; then
    exec python tools/bootstrap.py "$@"
else
    echo 'Chưa tìm thấy Python. Hãy cài Python 3.13 từ https://www.python.org/downloads/ rồi chạy lại.'
    exit 1
fi
