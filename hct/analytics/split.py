"""Chronological train/test days without shuffling."""
import math


def split_days(days, n_train_days=3, n_test_days=2):
    days = sorted(set(days))
    if len(days) < 2:
        raise ValueError("Cần ít nhất 2 phiên để chia huấn luyện và kiểm tra")
    if len(days) >= n_train_days + n_test_days:
        return days[:n_train_days], days[-n_test_days:]
    boundary = min(len(days) - 1, math.ceil(.6 * len(days)))
    return days[:boundary], days[boundary:]
