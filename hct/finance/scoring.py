"""Pure score transforms and evaluation metrics; no model fitting here."""
from bisect import bisect_left, bisect_right
import numpy as np
from .features import imbalance3


def ecdf_midrank(train, x):
    ordered = sorted(train)
    if not ordered:
        raise ValueError("ECDF c?n d? li?u hu?n luy?n")
    value = max(ordered[0], min(x, ordered[-1]))
    left, right = bisect_left(ordered, value), bisect_right(ordered, value)
    return (left + right) / (2 * len(ordered))


def score(fr, ft, fd, weights=(1/3, 1/3, 1/3)):
    if len(weights) != 3:
        raise ValueError("C?n ba tr?ng s? R, T, D")
    return 100 * sum(weight * value for weight, value in zip(weights, (fr, ft, fd)))


def bands(train_s):
    low, high = np.percentile(train_s, [33, 67], method="linear")
    return float(low), float(high)


def band_of(s, q33, q67):
    if s < q33:
        return "MONG"
    return "MANH" if s >= q67 else "TRUNG_BINH"


def auc(scores, labels):
    if len(scores) != len(labels):
        raise ValueError("?i?m v? nh?n ph?i c? c?ng ?? d?i")
    positives = sum(label == 1 for label in labels)
    negatives = sum(label == 0 for label in labels)
    if not positives or not negatives:
        return None
    ordered = sorted(zip(scores, labels))
    wins, negatives_before, start = 0, 0, 0
    while start < len(ordered):
        end = start + 1
        while end < len(ordered) and ordered[end][0] == ordered[start][0]:
            end += 1
        group = ordered[start:end]
        n_pos = sum(label == 1 for _, label in group)
        n_neg = len(group) - n_pos
        wins += n_pos * (negatives_before + n_neg / 2)
        negatives_before += n_neg
        start = end
    return wins / (positives * negatives)


def brier(p, y):
    if len(p) != len(y) or not len(p):
        raise ValueError("X?c su?t v? nh?n ph?i c?ng ?? d?i v? kh?ng r?ng")
    return sum((probability - label)**2 for probability, label in zip(p, y)) / len(p)
