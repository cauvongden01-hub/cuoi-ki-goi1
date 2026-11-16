import pytest
from hct.analytics.split import split_days


@pytest.mark.parametrize("n,expected", [(2, (1, 1)), (3, (2, 1)), (4, (3, 1)), (5, (3, 2))])
def test_chronological_split(n, expected):
    days = [f"2026-11-{d:02d}" for d in range(1, n + 1)]
    train, test = split_days(list(reversed(days)))
    assert (len(train), len(test)) == expected
    assert max(train) < min(test)
    assert set(train).isdisjoint(test)


def test_not_enough_days():
    with pytest.raises(ValueError):
        split_days(["2026-11-01"])
