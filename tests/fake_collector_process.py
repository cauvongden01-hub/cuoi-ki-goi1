"""Subprocess fixture: real collector loop, fake SDK, temporary DB, no dotenv."""
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from hct.collector import Collector,Store
from hct.collector_runtime import Control
from hct.config import load_config
from tests.fake_ssi import FakeClock,FakeSDK,QuoteMessage


def main():
    raw,stop_path,status_path=map(Path,sys.argv[1:])
    clock=FakeClock(); sdk=FakeSDK(clock,[[QuoteMessage()]*10000])
    original=sdk.Stream
    def stream(auth):
        result=original(auth); wait=result.wait
        def slow_wait(timeout_ms):
            time.sleep(.02); wait(timeout_ms)
        result.wait=slow_wait
        return result
    sdk.Stream=stream
    options=load_config()['collector']; options['batch_size']=1
    store=Store(raw,options,clock); control=Control(stop_path,status_path);store.control=control
    stop=threading.Event(); watcher=threading.Thread(target=control.watch,args=(stop,));watcher.start()
    try:
        Collector(sdk,store,options,clock=clock,stop=stop).run(references=False)
    finally:
        stop.set();watcher.join()


if __name__=='__main__': main()
