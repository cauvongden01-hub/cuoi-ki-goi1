"""In-memory market SDK double: no network, environment or real credentials."""
from dataclasses import dataclass
from datetime import timedelta
from types import SimpleNamespace

from hct.timeutil import parse_ts


class FakeClock:
    def __init__(self, stamp='2026-11-24 09:15:00'):
        self.value = parse_ts(stamp)
        self.elapsed = 0.

    def now(self):
        return self.value

    def monotonic(self):
        return self.elapsed

    def advance(self, seconds):
        self.elapsed += seconds
        self.value += timedelta(seconds=seconds)

    def wait(self, stop, seconds):
        if not stop.is_set():
            self.advance(seconds)
        return stop.is_set()


@dataclass
class QuoteMessage:
    symbol: str = 'ZAA'
    trading_time: str = '2026/11/24 09:15:00'
    bid_prices: tuple = (10000, 9900, 9800, 9700, 9600, 9500, 9400, 9300, 9200, 9100)
    extra: str = 'giữ đủ trường'


class FakeSDK:
    Board = SimpleNamespace(HOSE='HOSE')
    config = object()

    def __init__(self, clock, scripts=None):
        self.clock = clock
        self.scripts = list(scripts or [])
        self.calls = []
        self.refresh_fails = False
        self.auth_fails = 0
        self.master = [self.master_rows()]
        self.auths = []
        self.streams = []
        self.ohlc_fail_once = set()
        self.error_text = 'synthetic failure'

    def master_rows(self):
        return [dict(symbol=s,board='HOSE',trading_date=self.clock.now().strftime('%Y/%m/%d'),
                     ceiling=10700,floor=9300,ref_price=10000) for s in ('ZAA','ZAB')]

    def Auth(self, config):
        world = self
        class Auth:
            is_token_expired = False

            def __enter__(self):
                world.auths.append(self)
                return self

            def __exit__(self,*args):
                world.calls.append(('auth_close',world.clock.monotonic()))

            def authenticate(self):
                world.calls.append(('authenticate',world.clock.monotonic()))
                if world.auth_fails:
                    world.auth_fails -= 1
                    raise ValueError(world.error_text)
                self.is_token_expired = False

            def refresh(self):
                world.calls.append(('refresh',world.clock.monotonic()))
                if world.refresh_fails:
                    raise ValueError(world.error_text)
                self.is_token_expired = False
        return Auth()

    def Stream(self, auth):
        world = self
        actions = list(self.scripts.pop(0)) if self.scripts else ['end']
        class Stream:
            def __init__(self):
                self.streaming = self

            def __enter__(self):
                world.streams.append(self)
                return self

            def __exit__(self,*args):
                world.calls.append(('stream_close',world.clock.monotonic()))

            def connect(self):
                world.calls.append(('connect',world.clock.monotonic()))
                self.on_connection(SimpleNamespace(state='connected'))

            def subscribe_board(self, boards):
                assert boards==['HOSE']
                world.calls.append(('subscribe_board',world.clock.monotonic()))

            def subscribe_session_flag(self):
                world.calls.append(('subscribe_flag',world.clock.monotonic()))

            def wait(self,timeout_ms):
                action = actions.pop(0) if actions else 'end'
                if isinstance(action,(int,float)):
                    world.clock.advance(action)
                elif action=='end':
                    seconds=(world.clock.value.replace(hour=15,minute=0,second=0)-world.clock.value).total_seconds()
                    world.clock.advance(max(0,seconds))
                elif action=='disconnect':
                    self.on_connection(SimpleNamespace(state='disconnected',error=ValueError(world.error_text)))
                elif action=='expire':
                    auth.is_token_expired=True
                elif action=='error':
                    raise ValueError(world.error_text)
                else:
                    self.on_data(action)
        return Stream()

    def Data(self, auth):
        world = self
        class Data:
            def __init__(self):
                self.market_data=self

            def __enter__(self):
                return self

            def __exit__(self,*args):
                pass

            def get_master_data(self):
                world.calls.append(('master',world.clock.monotonic()))
                result=world.master.pop(0) if len(world.master)>1 else world.master[0]
                if isinstance(result,Exception):
                    raise result
                return result

            def get_securities_info_by_board(self,board):
                assert board=='HOSE'
                world.calls.append(('securities',world.clock.monotonic()))
                return [SimpleNamespace(symbol=s,board='HOSE',stock_type=kind) for s,kind in
                        [('ZAA','Stock'),('ZAB','Stock'),('CZZ2601','CW'),('EZZ','ETF')]]

            def get_ohlc_1day_historical(self,symbol,from_date,to_date):
                world.calls.append(('ohlc:'+symbol,world.clock.monotonic()))
                assert from_date=='2026/10/10 00:00:00' and to_date=='2026/11/24 23:59:59'
                if symbol in world.ohlc_fail_once:
                    world.ohlc_fail_once.remove(symbol)
                    raise ValueError(world.error_text)
                return [SimpleNamespace(trading_date='2026/11/23',open_price=10000,high_price=10100,
                         low_price=9900,close_price=10000,volume=100000,value=1000000000)]
        return Data()
