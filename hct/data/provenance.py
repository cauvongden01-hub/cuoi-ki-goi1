"""Offline source identity from the raw database, never from a filename."""
from contextlib import closing
from pathlib import Path
import sqlite3

MOCK_APPLICATION_ID = 1212372045  # Existing marker written by MockSource.


def source_label(source):
    if source not in ('mock','real'):
        raise ValueError('Chưa xác định nguồn dữ liệu; hãy chạy score trước khi xuất kết quả')
    return 'DỮ LIỆU MÔ PHỎNG' if source=='mock' else 'DỮ LIỆU THẬT'


def raw_source(path):
    with closing(sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True)) as reader:
        reader.execute("PRAGMA query_only=ON")
        identity = reader.execute("PRAGMA application_id").fetchone()[0]
    if identity == MOCK_APPLICATION_ID:
        return "mock"
    if identity == 0:  # Collector v3 uses ordinary SQLite without a mock marker.
        return "real"
    raise ValueError("Không nhận diện được nguồn của cơ sở dữ liệu đầu vào")
