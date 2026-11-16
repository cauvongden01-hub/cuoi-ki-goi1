"""Source-independent messages and canonical book events."""
from dataclasses import dataclass, field
from typing import Iterator, Protocol


@dataclass(frozen=True)
class RawMessage:
    id: int
    recv_ts: str
    trading_day: str
    channel: str | None
    payload: str


@dataclass(frozen=True)
class BookEvent:
    raw_id: int
    symbol: str
    trading_date: str
    recv_ts: str
    exch_time: str | None
    ceiling: int
    floor: int
    ref: int
    last_price: int | None
    total_vol: int | None
    bids: tuple[tuple[int | None, int | None], ...]
    asks: tuple[tuple[int | None, int | None], ...]
    trading_session: str | None = None
    trading_status: str | None = None
    warnings: tuple[str, ...] = field(default=(), compare=False)

    def signature(self):
        return (self.exch_time, self.total_vol, self.last_price, self.bids, self.asks)

    def db_values(self):
        levels = tuple(value for side in (self.bids, self.asks) for level in side for value in level)
        return (self.raw_id, self.symbol, self.trading_date, self.recv_ts,
                self.exch_time, self.ceiling, self.floor, self.ref,
                self.last_price, self.total_vol, *levels,
                self.trading_session, self.trading_status)


@dataclass(frozen=True)
class Reject:
    reason: str
    detail: str = ""


class Source(Protocol):
    def messages(self) -> Iterator[RawMessage]: ...

    def to_book_event(self, raw: RawMessage) -> BookEvent | Reject: ...
