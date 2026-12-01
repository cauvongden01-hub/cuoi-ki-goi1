"""Local process supervision. Never open dotenv, inspect secrets, or capture output."""
from contextlib import contextmanager
from datetime import time as dtime
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import threading
import time

from hct.timeutil import now_vietnam, vietnam_tz

ROOT=Path(__file__).resolve().parents[2]
MISSING='Chưa có cấu hình khóa, hãy dùng chế độ Phát lại'
OUTSIDE='Ngoài giờ thu thập (09:00–15:00, UTC+7).'
WEEKEND='Hôm nay sàn đóng cửa (cuối tuần)'
EXTERNAL='Đã có collector hoặc bộ chấm điểm chạy ngoài giao diện; hãy dừng bằng cửa sổ đã bật nó.'
FAILURE='Không thể thu thập. Hãy kiểm tra kết nối và cấu hình collector.'
_children={}


@contextmanager
def process_lock(path,timeout=.5):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('a+b') as handle:
        handle.seek(0)
        if os.name=='nt':
            import msvcrt
            if not path.stat().st_size:
                handle.write(b'0'); handle.flush(); handle.seek(0)
        else:
            import fcntl
        deadline=time.monotonic()+timeout
        while True:
            try:
                if os.name=='nt':
                    msvcrt.locking(handle.fileno(),msvcrt.LK_NBLCK,1)
                else:
                    fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
                break
            except OSError:
                if time.monotonic()>=deadline: raise
                time.sleep(.02)
        try:
            yield
        finally:
            handle.seek(0)
            if os.name=='nt':
                msvcrt.locking(handle.fileno(),msvcrt.LK_UNLCK,1)
            else:
                fcntl.flock(handle,fcntl.LOCK_UN)


class Platform:
    def inventory(self, root, stop_file=None):
        # Command lines are filtered within the OS helper; only numeric PIDs return.
        if os.name=='nt':
            predicate = "($_.CommandLine -match '-m\\s+hct\\s+.*\\b(?:collect|live)(?:\\s|$)' -or $_.CommandLine -match '-m\\s+hct\\.live_session(?:\\s|$)' -or $_.CommandLine -match 'collect_v3\\.py')"
            if stop_file:
                marker=str(stop_file).replace("'","''")
                predicate += " -and $_.CommandLine -match ('(?:\"|\\s)'+[regex]::Escape('"+marker+"')+'(?:\"|\\s|$)')"
            script="$ErrorActionPreference='Stop'; Get-CimInstance Win32_Process -Filter \"Name LIKE 'python%'\" | Where-Object { "+predicate+" } | Select-Object -ExpandProperty ProcessId"
            command=['powershell','-NoProfile','-NonInteractive','-Command',script]
        else:
            pattern=r'python[^ ]* .*collect_v3\.py|python[^ ]* .*-m hct (.* )?(collect|live)([[:space:]]|$)|python[^ ]* .*-m hct\.live_session([[:space:]]|$)'
            if stop_file:
                import re
                pattern=r'python[^ ]* .*-m hct(\.live_session| .*(collect|live)).*'+re.escape(str(stop_file))+r'([[:space:]]|$)'
            command=['pgrep','-f',pattern]
        result=subprocess.run(command,cwd=root,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                              timeout=4,creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
        if result.returncode not in ((0,) if os.name=='nt' else (0,1)):
            raise OSError('process inspection unavailable')
        return {int(value) for value in result.stdout.split() if value.isdigit()}

    def configured(self, root):
        # Only the collector child reads dotenv. No stdout/stderr or environment copied.
        result=subprocess.run([sys.executable,'-m','hct','collect','--check-config'],cwd=root,
            stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=5,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
        return result.returncode==0

    def spawn(self, root, raw, stop_file, status_file):
        model=Path(os.environ.get('HCT_DB',root/'data/hct.db')).resolve()
        command=[sys.executable,'-m','hct.live_session','--raw',str(raw),
                 '--db',str(model.parent/'hct_live.db'),'--model-db',str(model),
                 '--ui-parent-pid',str(os.getpid()),
                 '--stop-file',str(stop_file),'--status-file',str(status_file)]
        process=subprocess.Popen(command,cwd=root,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
        _children[process.pid]=process
        return process.pid

    def alive(self, root, pid, stop_file):
        child=_children.get(pid)
        if child is not None:
            return child.poll() is None
        return pid in self.inventory(root,stop_file)

    def terminate(self, pid, kill=False):
        child=_children.get(pid)
        if child and os.name!='nt':
            child.kill() if kill else child.terminate()
        elif os.name=='nt':
            subprocess.run(['taskkill','/PID',str(pid),'/T',*(['/F'] if kill else [])],
                           stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=4,
                           creationflags=subprocess.CREATE_NO_WINDOW)
        else:
            os.kill(pid,signal.SIGKILL if kill else signal.SIGTERM)


class Controller:
    def __init__(self,root=ROOT,backend=None,clock=now_vietnam):
        self.root=Path(root).resolve(); self.backend=backend or Platform(); self.clock=clock
        self.data=self.root/'data'
        self.pid_file=self.data/'.collector.pid'
        self.stop_file=self.data/'.collector.stop'
        self.status_file=self.data/'.collector.status'
        self.error_file=self.data/'.collector.error'
        self.user_stop_file=self.data/'.collector.user-stop'
        self.lock_file=self.data/'.collector.lock'
        self.failed=False

    def _error(self):
        self.failed=True
        try:
            self.data.mkdir(parents=True,exist_ok=True)
            self.error_file.touch()
        except OSError:
            pass  # Never let filesystem exception text reach Streamlit or a thread log.

    def _pid(self):
        try:
            value=int(self.pid_file.read_text(encoding='ascii'))
            return value if value>0 else None
        except (OSError,ValueError):
            return None

    def _state(self):
        try:
            state=json.loads(self.status_file.read_text(encoding='utf-8')).get('state')
            return state if state in ('running','stopped','error') else None
        except (OSError,ValueError,AttributeError):
            return None

    def _user_stop_pid(self):
        try:return int(self.user_stop_file.read_text(encoding='ascii'))
        except (OSError,ValueError):return None

    def _status(self):
        pid=self._pid()
        alive=bool(pid and self.backend.alive(self.root,pid,self.stop_file))
        if pid and not alive:
            requested=self._user_stop_pid()==pid
            last_state=self._state()
            normal=requested or last_state=='stopped' or (last_state!='error' and (self.stop_file.exists() or self.clock().time()>=dtime(15)))
            if not normal:
                self.error_file.touch()
            if requested:
                self.error_file.unlink(missing_ok=True)
                self.user_stop_file.unlink(missing_ok=True)
                self.failed=False
            self.pid_file.unlink(missing_ok=True)
            self.stop_file.unlink(missing_ok=True)
        owned=(self.backend.inventory(self.root,self.stop_file)|{pid}) if alive else set()
        external=self.backend.inventory(self.root)-owned
        state='Lỗi' if self.failed or self.error_file.exists() else 'Đang chạy' if alive or external else 'Đã dừng'
        if alive and self._state()=='error': state='Lỗi'
        now=self.clock()
        now=now.replace(tzinfo=vietnam_tz()) if now.tzinfo is None else now.astimezone(vietnam_tz())
        reason=(WEEKEND if now.weekday()>=5 else EXTERNAL if external else
                OUTSIDE if not dtime(9)<=now.time()<dtime(15) else None)
        if reason is None and not alive:
            if not (self.root/'.env').is_file() or not self.backend.configured(self.root): reason=MISSING
        return dict(state=state,reason=reason,can_start=not alive and reason is None,
                    can_stop=alive and not self.stop_file.exists(),
                    message=FAILURE if state=='Lỗi' else 'Đang dừng thu thập…' if alive and self.stop_file.exists() else '')

    def status(self):
        try:
            with process_lock(self.lock_file): return self._status()
        except Exception:
            return dict(state='Lỗi',reason='Chưa kiểm tra được tiến trình thu thập.',
                        can_start=False,can_stop=False,message=FAILURE)

    def start(self):
        try:
            with process_lock(self.lock_file):
                state=self._status()
                if not state['can_start']: return
                from hct.config import load_config
                raw=Path(load_config(self.root/'config.yaml')['paths']['raw_db'])
                raw=raw if raw.is_absolute() else self.root/raw
                self.stop_file.unlink(missing_ok=True); self.status_file.unlink(missing_ok=True)
                self.user_stop_file.unlink(missing_ok=True)
                self.error_file.unlink(missing_ok=True)
                self.failed=False
                pid=self.backend.spawn(self.root,raw,self.stop_file,self.status_file)
                temporary=self.pid_file.with_suffix('.tmp')
                try:
                    temporary.write_text(str(pid),encoding='ascii'); temporary.replace(self.pid_file)
                except Exception:
                    self.backend.terminate(pid,kill=True)
                    raise
        except Exception:
            self._error()

    def stop(self):
        try:
            with process_lock(self.lock_file):
                if not self._status()['can_stop']: return
                pid=self._pid()
                temporary=self.user_stop_file.with_suffix('.request.tmp')
                temporary.write_text(str(pid),encoding='ascii');temporary.replace(self.user_stop_file)
                self.stop_file.touch()
            # Never wait on the Streamlit thread. A new start stays disabled until exit.
            threading.Thread(target=self._finish_stop,args=(pid,),daemon=True).start()
        except Exception:
            self._error()

    def _finish_stop(self,pid):
        try:
            for timeout,action in ((8,False),(3,True),(3,None)):
                deadline=time.monotonic()+timeout
                while self.backend.alive(self.root,pid,self.stop_file) and time.monotonic()<deadline:
                    time.sleep(.2)
                if not self.backend.alive(self.root,pid,self.stop_file): break
                if action is None: raise OSError()
                # Verify identity again before touching an OS process after a restart.
                if pid not in self.backend.inventory(self.root,self.stop_file): raise OSError()
                self.backend.terminate(pid,kill=action)
            with process_lock(self.lock_file,timeout=6):
                if self.backend.alive(self.root,pid,self.stop_file): raise OSError()
                if self._pid()==pid:
                    self.pid_file.unlink(missing_ok=True); self.stop_file.unlink(missing_ok=True)
                    if self._user_stop_pid()==pid:self.user_stop_file.unlink(missing_ok=True)
                    self.error_file.unlink(missing_ok=True)
                    self.failed=False
        except Exception:
            self._error()
