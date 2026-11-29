"""Build a read-only UI distribution from an untouched full database."""
import argparse
import hashlib
import json
from pathlib import Path
import sqlite3


def digest(connection, table):
    result = hashlib.sha256()
    for row in connection.execute(f'SELECT * FROM "{table}" ORDER BY rowid'):
        result.update(json.dumps(row, ensure_ascii=False, separators=(',', ':')).encode('utf-8'))
        result.update(b'\n')
    return result.hexdigest()


def compact(source, target):
    source, target = Path(source).resolve(), Path(target).resolve()
    if source == target or target.exists():
        raise ValueError('Đích phải là tệp mới, khác DB nguồn.')
    target.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(source.as_uri() + '?mode=ro', uri=True) as src, sqlite3.connect(target) as dst:
        src.execute('PRAGMA query_only=ON')
        schema = src.execute("SELECT name,sql FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall()
        counts = {}
        for name, sql in schema:
            dst.execute(sql)
            if name in ('rejected_messages', 'live_checkpoint', 'live_event_times'):
                counts[name] = 0
                continue
            query = f'SELECT * FROM "{name}" ORDER BY rowid'
            if name == 'book_events':
                # UI only asks for the last global exchange timestamp, including
                # arbitrary cutoffs. Keep an ORIGINAL row for EVERY timestamp.
                query = ('SELECT * FROM book_events WHERE raw_id IN '
                         '(SELECT MIN(raw_id) FROM book_events GROUP BY trading_date,event_ts) ORDER BY rowid')
            cursor = src.execute(query)
            placeholders = ','.join('?' for _ in cursor.description)
            count = 0
            while rows := cursor.fetchmany(5000):
                dst.executemany(f'INSERT INTO "{name}" VALUES ({placeholders})', rows)
                count += len(rows)
            counts[name] = count
        for (sql,) in src.execute("SELECT sql FROM sqlite_master WHERE type='index' AND sql IS NOT NULL"):
            dst.execute(sql)
        dst.commit()
        for name, _ in schema:
            if name not in ('book_events', 'rejected_messages', 'live_checkpoint', 'live_event_times'):
                if digest(src, name) != digest(dst, name):
                    raise ValueError(f'Đối chiếu không khớp: {name}')
        query = 'SELECT DISTINCT trading_date,event_ts FROM book_events ORDER BY trading_date,event_ts'
        if src.execute(query).fetchall() != dst.execute(query).fetchall():
            raise ValueError('Không giữ đủ mốc cập nhật giao diện.')
        if dst.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
            raise ValueError('DB gọn không toàn vẹn.')
        dst.execute('VACUUM')
    return {'source_bytes': source.stat().st_size, 'demo_bytes': target.stat().st_size,
            'rows': counts, 'verified': True}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Tạo DB giao diện gọn; nguồn chỉ đọc.')
    parser.add_argument('--source', type=Path, default=Path('data/hct.db'))
    parser.add_argument('--out', type=Path, default=Path('data/hct_demo.db'))
    args = parser.parse_args()
    print(json.dumps(compact(args.source, args.out), ensure_ascii=False, indent=2))
