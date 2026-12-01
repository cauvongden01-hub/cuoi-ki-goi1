"""Owned pair integration double: real supervision, fake market SDK, no config keys."""
from pathlib import Path
import os,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))


def publish_pid(path):
    temporary=path.with_suffix('.tmp')
    temporary.write_text(str(os.getpid()),encoding='ascii')
    temporary.replace(path)


def main():
    folder=Path(sys.argv[2]);folder.mkdir(parents=True,exist_ok=True)
    stop=folder/'stop'
    if sys.argv[1]=='worker':
        role=sys.argv[3];parent=int(sys.argv[4])
        from hct.process_guard import watch_parent
        from hct.timeutil import parse_ts
        import threading
        threading.Thread(target=watch_parent,args=(parent,stop),
            kwargs={'clock':lambda:parse_ts('2026-12-01 10:00:00')},daemon=True).start()
        publish_pid(folder/(role+'.pid'))
        if role=='collector':
            from tests.fake_collector_process import main as collect
            sys.argv=[sys.argv[0],str(folder/'raw.db'),str(stop),str(folder/'worker.status')]
            collect()
        else:
            import sqlite3
            with sqlite3.connect(folder/'hct_live.db') as c:
                c.execute('CREATE TABLE IF NOT EXISTS worker_ready(value)')
                c.execute('INSERT INTO worker_ready VALUES (1)')
            while not stop.exists():time.sleep(.05)
        return
    from hct.live_session import run_session
    from hct.timeutil import parse_ts
    publish_pid(folder/'owner.pid')
    def spawn(command,**kwargs):
        role='collector' if command[3]=='collect' else 'scorer'
        return subprocess.Popen([sys.executable,str(Path(__file__).resolve()),'worker',str(folder),role,str(os.getpid())],**kwargs)
    run_session(folder/'raw.db',folder/'hct_live.db',folder/'hct.db',stop,folder/'status',
        clock=lambda:parse_ts('2026-12-01 10:00:00'),spawn=spawn,prepare=lambda *args:None)


if __name__=='__main__':main()
