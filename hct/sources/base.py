"""Source-independent messages and canonical v3 book events."""
from dataclasses import dataclass, field
from typing import Iterator, Protocol

@dataclass(frozen=True)
class RawMessage:
    id: int
    recv_ts: str
    trading_day: str
    channel: str | None
    payload: str

@dataclass
class Context:
    master: dict
    universe: set[str]

@dataclass(frozen=True)
class BookEvent:
    raw_id: int
    symbol: str
    trading_date: str
    recv_ts: str
    exch_time: str
    ceiling: int
    floor: int
    ref: int
    bids: tuple[tuple[int | None, int | None], ...]
    asks: tuple[tuple[int | None, int | None], ...]
    warnings: tuple[str, ...] = field(default=(), compare=False)

    def signature(self):
        return self.exch_time, self.bids, self.asks

    def db_values(self):
        levels = tuple(value for side in (self.bids, self.asks) for level in side for value in level)
        return (self.raw_id, self.symbol, self.trading_date, self.recv_ts,
                self.exch_time, self.ceiling, self.floor, self.ref, *levels)

@dataclass(frozen=True)
class Reject:
    reason: str
    detail: str = ""

@dataclass(frozen=True)
class Skip:
    reason: str = "other_channel"

class Source(Protocol):
    def messages(self) -> Iterator[RawMessage]: ...
    def to_book_event(self, raw: RawMessage, ctx: Context) -> BookEvent | Reject | Skip: ...
