"""UI-owned collector/scorer pair. Only the collector may load credentials."""
import argparse
from contextlib import closing
import json
import os
from pathlib import Path
import signal
import sqlite3
import subprocess
import sys
import time

from hct.config import load_config
from hct.db import init_db
from hct.live import _model
from hct.timeutil import now_vietnam


def validate_paths(raw, db, model_db):
    raw, db, model_db = (Path(p).absolute() for p in (raw, db, model_db))
    if db.name != 'hct_live.db' or db.parent.resolve() != model_db.parent.resolve() or db.is_symlink():
        raise ValueError('Chỉ ghi vào DB trực tiếp riêng')
    protected = [raw, model_db, model_db.parent/'hct.db', model_db.parent/'hct_demo.db']
    if any(db.resolve() == p.resolve() or (db.exists() and p.exists() and db.samefile(p)) for p in protected):
        raise ValueError('DB trực tiếp phải khác DB phát lại và DB thô')
    return raw.resolve(), db.resolve(), model_db.resolve()


def seed_model(raw, db, model_db, config, now):
    raw, db, model_db = validate_paths(raw, db, model_db)
    with closing(sqlite3.connect(model_db.as_uri()+'?mode=ro', uri=True)) as source:
        source.row_factory = sqlite3.Row
        source.execute('PRAGMA query_only=ON')
        model = _model(source, now.date().isoformat(), 'real', config)
        row = source.execute('SELECT * FROM models WHERE model_id=?', (model['model_id'],)).fetchone()
    init_db(db)
    with closing(sqlite3.connect(db)) as target, target:
        existing=target.execute('SELECT * FROM models WHERE model_id=?',(model['model_id'],)).fetchone()
        if existing is not None and tuple(existing)!=tuple(row):
            raise ValueError('Mô hình trực tiếp đã lưu khác mô hình nguồn; không tự thay tham số')
        # Copy only frozen parameters; never fit/evaluate or copy session results.
        target.execute('INSERT OR IGNORE INTO models VALUES (?,?,?,?,?)', tuple(row))


def write_state(path, state):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    temporary=path.with_suffix('.session.tmp')
    temporary.write_text(json.dumps({'state':state}),encoding='utf-8')
    for attempt in range(5):
        try:
            temporary.replace(path)
            break
        except PermissionError:
            if attempt==4:raise
            time.sleep(.02)


def stop_children(children, stop_file, *, sleep=time.sleep):
    Path(stop_file).touch()
    # Popen objects, not discovered PIDs: these are exactly our children.
    for child in children:
        try: child.wait(timeout=4)
        except subprocess.TimeoutExpired:
            if os.name=='nt':
                subprocess.run(['taskkill','/PID',str(child.pid),'/T','/F'],
                               stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                               creationflags=subprocess.CREATE_NO_WINDOW,timeout=4)
            else:
                child.terminate()
    for child in children:
        try: child.wait(timeout=2)
        except subprocess.TimeoutExpired:
            if os.name=='nt':
                subprocess.run(['taskkill','/PID',str(child.pid),'/T','/F'],
                               stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                               creationflags=subprocess.CREATE_NO_WINDOW,timeout=4)
            child.kill(); child.wait(timeout=3)


def run_session(raw, db, model_db, stop_file, status_file, *, clock=now_vietnam,
                spawn=subprocess.Popen, sleep=time.sleep, prepare=seed_model):
    children=[]; state='stopped'
    stop_file=Path(stop_file)
    def request_stop(*_): stop_file.touch()
    handlers={}
    try:
        for name in ('SIGTERM','SIGINT'):
            signum=getattr(signal,name)
            try: handlers[signum]=signal.signal(signum,request_stop)
            except ValueError: pass  # Unit tests may run this on another thread.
        now=clock()
        if now.hour>=15 or stop_file.exists(): return
        raw,db,model_db=validate_paths(raw,db,model_db)
        prepare(raw,db,model_db,load_config(),now)
        common=['--stop-file',str(stop_file),'--parent-pid',str(os.getpid())]
        commands=[
            [sys.executable,'-m','hct','collect','--db',str(raw),
             '--status-file',str(Path(status_file).with_name('.collector.worker.status')),*common],
            [sys.executable,'-m','hct','live','--raw',str(raw),'--db',str(db),
             '--every','30','--wait-for-data',*common],
        ]
        worker_status=Path(status_file).with_name('.collector.worker.status')
        worker_status.unlink(missing_ok=True)
        for command in commands:
            children.append(spawn(command,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
                                  stderr=subprocess.DEVNULL,
                                  creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0))
        write_state(status_file,'running')
        reported='running'
        while not stop_file.exists() and clock().hour<15:
            if any(child.poll() is not None for child in children):
                state='stopped' if stop_file.exists() or clock().hour>=15 else 'error'
                break
            try:
                worker_state=json.loads(worker_status.read_text(encoding='utf-8')).get('state')
            except (OSError,ValueError,AttributeError):worker_state=None
            current='error' if worker_state=='error' else 'running'
            if current!=reported:
                write_state(status_file,current);reported=current
            sleep(.2)
    except Exception:
        state='error'  # Never serialize exception messages, paths or credentials.
    finally:
        try: stop_children(children,stop_file,sleep=sleep)
        finally:
            write_state(status_file,state)
            for signum,handler in handlers.items(): signal.signal(signum,handler)


def main():
    parser=argparse.ArgumentParser()
    for name in ('raw','db','model-db','stop-file','status-file'):
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--ui-parent-pid',type=int)
    args=parser.parse_args()
    if args.ui_parent_pid:
        from hct.process_guard import start_guard
        start_guard(args.ui_parent_pid,args.stop_file)
    run_session(args.raw,args.db,args.model_db,args.stop_file,args.status_file)


if __name__=='__main__': main()
