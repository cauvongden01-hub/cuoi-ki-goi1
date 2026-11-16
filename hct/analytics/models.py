"""Train-only ECDF transforms and regularized probability calibration."""
from bisect import bisect_left, bisect_right
import math
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

METHODS = ("S", "raw_Q", "logit_RTD", "imbalance3")


def fit_ecdfs(rows, train_days, min_samples=20):
    result = {}
    for side in ("CEIL", "FLOOR"):
        eligible = [row for row in rows if row["trading_date"] in train_days
                    and row["side"] == side and row["status"] == "OK"]
        if len(eligible) >= min_samples:
            result[side] = {key: sorted(row[key] for row in eligible) for key in ("r", "t", "d")}
    return result


def transform_ecdf(ordered, value):
    value = max(ordered[0], min(value, ordered[-1]))
    return (bisect_left(ordered, value) + bisect_right(ordered, value)) / (2 * len(ordered))


def predictors(row, method):
    return {"S": [row["s"]], "raw_Q": [math.log(row["q"])],
            "logit_RTD": [row["r"], row["t"], row["d"]],
            "imbalance3": [row["imb3"] or 0.0]}[method]


def fit_calibrator(observations, method):
    if not observations or len({row["y"] for row in observations}) < 2:
        return None
    X = [predictors(row, method) for row in observations]
    scaler = StandardScaler().fit(X)
    model = LogisticRegression(C=1.0, solver="lbfgs", max_iter=2000, tol=1e-10)
    model.fit(scaler.transform(X), [row["y"] for row in observations])
    return {"mean": scaler.mean_.tolist(), "scale": scaler.scale_.tolist(),
            "coef": model.coef_[0].tolist(), "intercept": float(model.intercept_[0])}


def probabilities(model, observations, method):
    if model is None or not observations:
        return []
    X = np.asarray([predictors(row, method) for row in observations], float)
    z = ((X - model["mean"]) / model["scale"]) @ np.asarray(model["coef"]) + model["intercept"]
    return (1 / (1 + np.exp(-np.clip(z, -700, 700)))).tolist()
