"""Evaluate alerts on valid future trading-minute windows."""
import numpy as np


def evaluate_alerts(rows, sequences, test_days, threshold, horizon=15, min_events=20):
    alerted, baseline = [], []
    for row in rows:
        if row["trading_date"] not in test_days or row.get("delta_s") is None or threshold is None:
            continue
        sequence = sequences[(row["trading_date"], row["symbol"])]
        index = row["index"]
        if index + horizon >= len(sequence):
            continue
        future = sequence[index + 1:index + horizon + 1]
        # Gap marks are not compared; they neither prove a break nor reset a
        # streak. This also preserves the reference's trading-minute horizon.
        lead = next((minute for minute, slot in enumerate(future, 1)
                     if not slot["gap"] and slot["state"] != row["side"]), None)
        (alerted if row["delta_s"] <= threshold else baseline).append(lead)
    enough = len(alerted) >= min_events
    leads = [lead for lead in alerted if lead is not None]
    return {"n_alert": len(alerted),
            "precision_break_15m": len(leads) / len(alerted) if alerted and enough else None,
            "base_rate_non_alert": sum(lead is not None for lead in baseline) / len(baseline) if baseline and enough else None,
            "mean_lead_min": float(np.mean(leads)) if leads and enough else None,
            "note": "" if enough else "chua_ket_luan"}
