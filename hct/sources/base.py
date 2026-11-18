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
    event_ts: str
    recv_ts: str | None
    ceiling: int
    floor: int
    ref: int
    bids: tuple[tuple[int | None, int | None], ...]
    asks: tuple[tuple[int | None, int | None], ...]
    warnings: tuple[str, ...] = field(default=(), compare=False)

    def signature(self):
        return self.bids, self.asks

    def db_values(self):
        levels = tuple(value for side in (self.bids, self.asks) for level in side for value in level)
        return (self.raw_id, self.symbol, self.trading_date, self.event_ts,
                self.recv_ts, self.ceiling, self.floor, self.ref, *levels)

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
