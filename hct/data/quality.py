"""Per-day cleaning metrics; later stages own gap/history/REST metrics."""
from collections import Counter, defaultdict
from statistics import median

REASONS = ("bad_json", "missing_symbol", "not_in_scope", "missing_reference_prices",
           "price_order", "negative_volume", "stale_date", "duplicate", "out_of_order")
OWNED_METRICS = ("raw_total", "accepted", "skipped:other_channel", "clock_skew",
                 "band_unexpected", "symbols_seen", "clock_offset_median",
                 *("rejected:" + reason for reason in REASONS))


class CleaningQuality:
    def __init__(self):
        self.days = defaultdict(Counter)
        self.symbols = defaultdict(set)
        self.stats = Counter()
        self.offsets = defaultdict(list)

    def record_offset(self, day, seconds):
        self.offsets[day].append(seconds)
        if abs(seconds) > 120:
            self.days[day]["clock_skew"] += 1

    def record(self, day, outcome, event=None):
        counts = self.days[day]
        counts["raw_total"] += 1
        counts[outcome] += 1
        self.stats[outcome] += 1
        if event is not None:
            self.symbols[day].add(event.symbol)
            counts.update(event.warnings)

    def write(self, conn):
        # Replace only cleaning-owned metrics, including days removed from input.
        placeholders = ",".join("?" for _ in OWNED_METRICS)
        conn.execute(f"DELETE FROM data_quality WHERE metric IN ({placeholders})", OWNED_METRICS)
        for day, counts in sorted(self.days.items()):
            counts["symbols_seen"] = len(self.symbols[day])
            counts["clock_offset_median"] = median(self.offsets[day]) if self.offsets[day] else None
            conn.executemany("INSERT INTO data_quality VALUES (?, ?, ?)",
                             [(day, metric, counts[metric]) for metric in OWNED_METRICS])
