import hashlib
import io
import zipfile

import pytest

from tools import download_demo


def test_existing_database_never_downloaded_or_overwritten(tmp_path):
    target = tmp_path / 'data/hct.db'
    target.parent.mkdir()
    target.write_bytes(b'existing')
    def forbidden(*args, **kwargs):
        raise AssertionError('Network must not run')
    assert download_demo.ensure_demo(tmp_path, forbidden) == target
    assert target.read_bytes() == b'existing'


def test_verified_download_extracts_only_demo_and_reports(tmp_path, monkeypatch):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w') as archive:
        archive.writestr('data/hct_demo.db', b'demo')
        archive.writestr(download_demo.OFFICIAL + 'summary.json', '{}')
        archive.writestr('data/hct_live.db', b'never')
        archive.writestr('unrelated.txt', 'never')
    payload = buffer.getvalue()
    monkeypatch.setattr(download_demo, 'SHA256', hashlib.sha256(payload).hexdigest())
    target = download_demo.ensure_demo(tmp_path, lambda *a, **kw: io.BytesIO(payload))
    assert target.read_bytes() == b'demo'
    assert (tmp_path / download_demo.OFFICIAL / 'summary.json').exists()
    assert not (tmp_path / 'data/hct_live.db').exists()
    assert not (tmp_path / 'unrelated.txt').exists()


def test_bad_checksum_leaves_database_absent(tmp_path):
    with pytest.raises(ValueError, match='mã kiểm tra'):
        download_demo.ensure_demo(tmp_path, lambda *a, **kw: io.BytesIO(b'bad'))
    assert not (tmp_path / 'data/hct_demo.db').exists()
