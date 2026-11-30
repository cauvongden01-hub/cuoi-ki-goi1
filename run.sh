#!/usr/bin/env sh
set -eu
export PYTHONUTF8=1
cd "$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
root_dir=$(pwd)
echo '[1/3] Kiểm tra Python; nếu thiếu sẽ tự tải vào thư mục dự án.'
probe='import sys,struct,venv,ensurepip; sys.exit(0 if (3,12)<=sys.version_info[:2]<=(3,13) and struct.calcsize("P")==8 else 1)'
for candidate in "$root_dir/.venv/bin/python" "$root_dir"/.runtime/python/*/bin/python3.13 python3.13 python3.12 python3 python; do
    if "$candidate" -c "$probe" >/dev/null 2>&1; then
        exec "$candidate" tools/bootstrap.py "$@"
    fi
done
echo 'Chưa có Python 3.12–3.13 phù hợp. Đang tải Python 3.13 riêng cho LimitLock…'
runtime_dir="$root_dir/.runtime"
mkdir -p "$runtime_dir"
export UV_UNMANAGED_INSTALL="$runtime_dir/uv"
export UV_PYTHON_INSTALL_DIR="$runtime_dir/python"
export UV_PYTHON_BIN_DIR="$runtime_dir/bin"
export UV_PYTHON_INSTALL_BIN=false
export UV_PYTHON_NO_REGISTRY=true
export UV_CACHE_DIR="$runtime_dir/cache"
uv_bin="$UV_UNMANAGED_INSTALL/uv"
fail() {
    echo 'Không tải/khởi động được Python. Kiểm tra Internet và quyền ghi thư mục rồi chạy lại; hoặc tự cài Python 3.13 từ python.org.' >&2
    exit 1
}
if [ ! -x "$uv_bin" ]; then
    installer="$runtime_dir/install-uv.sh"
    if command -v curl >/dev/null 2>&1; then
        curl --fail --location --proto '=https' --tlsv1.2 --connect-timeout 20 --max-time 120 'https://astral.sh/uv/install.sh' -o "$installer" || fail
    elif command -v wget >/dev/null 2>&1; then
        wget --https-only --timeout=120 -O "$installer" 'https://astral.sh/uv/install.sh' || fail
    else
        echo 'Cần curl hoặc wget để tải Python tự động.' >&2
        fail
    fi
    sh "$installer" || fail
fi
[ -x "$uv_bin" ] || fail
"$uv_bin" python install 3.13 --no-progress || fail
python_bin=$("$uv_bin" python find --managed-python --no-python-downloads 3.13) || fail
"$python_bin" -c "$probe" >/dev/null 2>&1 || fail
exec "$python_bin" tools/bootstrap.py "$@"
