"""Classify the first book level using normalized integer prices."""
import math


def _positive_int(value):
    try:
        number = float(value)
        result = round(number) if math.isfinite(number) else 0
        return result if result > 0 else None
    except (TypeError, ValueError, OverflowError):
        return None


def _first(levels):
    if not levels:
        return None, None
    return tuple(_positive_int(value) for value in levels[0])


def book_state(ceiling, floor, bids, asks):
    bp, bv = _first(bids)
    ap, av = _first(asks)
    for limit, price, volume, other_price, other_volume, side in (
        (ceiling, bp, bv, ap, av, "CEIL"),
        (floor, ap, av, bp, bv, "FLOOR"),
    ):
        boundary = _positive_int(limit)
        if boundary is not None and price == boundary and volume is not None:
            if other_price is None or other_volume is None:
                return side, volume
            if other_price == boundary:
                return "CONTESTED", None
    return "NONE", None
