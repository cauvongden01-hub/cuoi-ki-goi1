"""Owned worker watchdog: no process command lines, credentials or network."""
import os
from pathlib import Path
import threading
import time
from hct.timeutil import now_vietnam


def parent_alive(pid):
    if os.name == 'nt':
        import ctypes
        from ctypes import wintypes
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        kernel.OpenProcess.restype = wintypes.HANDLE
        handle = kernel.OpenProcess(0x00100000, False, pid)
        if not handle: return False
        try:
            kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
            return kernel.WaitForSingleObject(handle, 0) == 258
        finally:
            kernel.CloseHandle.argtypes = [wintypes.HANDLE]
            kernel.CloseHandle(handle)
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def watch_parent(parent, stop_file, *, clock=now_vietnam, alive=parent_alive,
                 sleep=time.sleep, exit_process=os._exit, grace=10):
    """Give workers time to flush; a stuck owned worker cannot outlive its owner."""
    while alive(parent) and clock().hour < 15 and not Path(stop_file).exists():
        sleep(.2)
    Path(stop_file).touch()
    sleep(grace)
    exit_process(0)


def start_guard(parent, stop_file):
    if parent is None: return
    # Windows venv launchers may insert a redirector between owner and worker.
    if not stop_file or parent<=0 or parent==os.getpid():
        raise ValueError('Tiến trình giám sát không hợp lệ')
    alive=parent_alive if os.name=='nt' else lambda pid:os.getppid()==pid and parent_alive(pid)
    threading.Thread(target=watch_parent, args=(parent, stop_file),kwargs={'alive':alive}, daemon=True).start()
