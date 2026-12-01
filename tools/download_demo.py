"""Download only public demo data, verified against the published release."""
import hashlib
import os
from pathlib import Path
import tempfile
from urllib.request import urlopen
import zipfile

URL = ('https://github.com/cauvongden01-hub/cuoi-ki-goi1/releases/download/'
       'v1.0/K244141648_LeAnhThu_Cuoiky_v3_LimitLock.zip')
SHA256 = 'c3897f68ecebbffd28f4d67cdfdee4721b2aaa1524264b29bc81968e3f73f4bc'
OFFICIAL = 'out/official_real_20261117_23_01/'


def ensure_demo(root, opener=urlopen):
    root = Path(root)
    for name in ('data/hct_demo.db', 'data/hct.db'):
        if (root / name).is_file():
            return root / name
    print('Chưa có DB: đang tải dữ liệu 5 phiên từ GitHub (khoảng 24 MB)…', flush=True)
    with tempfile.TemporaryDirectory(prefix='limitlock-data-') as folder:
        archive = Path(folder) / 'demo.zip'
        digest = hashlib.sha256()
        total = 0
        with opener(URL, timeout=120) as response, archive.open('wb') as output:
            while chunk := response.read(1024 * 1024):
                total += len(chunk)
                if total > 40 * 1024 * 1024:
                    raise ValueError('Gói dữ liệu vượt dung lượng dự kiến.')
                digest.update(chunk)
                output.write(chunk)
        if digest.hexdigest() != SHA256:
            raise ValueError('Gói dữ liệu không khớp mã kiểm tra; chưa cài dữ liệu.')
        with zipfile.ZipFile(archive) as bundle:
            selected = [item for item in bundle.infolist()
                        if not item.is_dir() and (item.filename == 'data/hct_demo.db'
                        or item.filename.startswith(OFFICIAL))]
            if not any(item.filename == 'data/hct_demo.db' for item in selected):
                raise ValueError('Gói tải về thiếu DB giao diện.')
            for item in selected:
                destination = root / item.filename
                if not destination.resolve().is_relative_to(root.resolve()):
                    raise ValueError('Đường dẫn dữ liệu không hợp lệ.')
                if destination.exists():
                    continue
                destination.parent.mkdir(parents=True, exist_ok=True)
                # Exclusive creation preserves existing files, including concurrent launches.
                try:
                    with destination.open('xb') as output:
                        output.write(bundle.read(item))
                except FileExistsError:
                    pass
                except Exception:
                    destination.unlink(missing_ok=True)
                    raise
    print('Đã sẵn sàng dữ liệu 5 phiên; không cần khóa API.', flush=True)
    return root / 'data/hct_demo.db'
