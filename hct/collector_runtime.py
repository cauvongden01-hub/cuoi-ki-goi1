"""Collector-child-only configuration probe and fixed-vocabulary control signals."""
import json
import os
from pathlib import Path
import threading


def configured(env_path):
    from hct.config import load_env
    load_env(env_path)
    return bool(os.environ.get('SSI_API_KEY') and os.environ.get('SSI_API_SECRET'))


class Control:
    def __init__(self, stop_file=None, status_file=None):
        self.stop_file = Path(stop_file) if stop_file else None
        self.status_file = Path(status_file) if status_file else None
        self.lock = threading.Lock()

    def event(self, event):
        states = {'session_failed':'error', 'connection_lost':'error', 'silent':'error',
                  'subscribed':'running', 'end_of_day':'stopped', 'stopped':'stopped',
                  'stopped_by_user':'stopped'}
        state = states.get(event)
        if state and self.status_file:
            with self.lock:
                target = self.status_file
                temporary = target.with_suffix('.tmp')
                temporary.write_text(json.dumps({'state':state}), encoding='utf-8')
                temporary.replace(target)

    def watch(self, stop):
        while not stop.wait(.2):
            if self.stop_file and self.stop_file.exists():
                stop.set()
                return
