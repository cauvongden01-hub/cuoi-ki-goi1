"""UTF-8 CSV and standalone report figures, always labelled simulation."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from .evaluate import DISCLAIMER, LIMITATION


def export_database(db, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(Path(db))) as conn:
        model = conn.execute("SELECT params_json FROM models ORDER BY model_id LIMIT 1").fetchone()
        if not model or "evaluation" not in json.loads(model[0]):
            raise ValueError("Chưa có kết quả. Hãy chạy evaluate trước export")
        summary = json.loads(model[0])["evaluation"]
        for table in ("scores", "observations", "eval_results", "data_quality"):
            frame = pd.read_sql_query(f"SELECT * FROM {table} ORDER BY 1,2,3", conn)
            frame.insert(0, "nguon", "DỮ LIỆU MÔ PHỎNG")
            frame.to_csv(out / f"{table}.csv", index=False, encoding="utf-8-sig")
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "README.txt").write_text("DỮ LIỆU MÔ PHỎNG\n" + summary["conclusion"] + "\n" + LIMITATION + "\n" + DISCLAIMER + "\n", encoding="utf-8")
    for metric in ("auc", "brier"):
        rows = list(summary["models"].values())
        fig, ax = plt.subplots(figsize=(8, 4.5))
        names, values = [r["name"] for r in rows], [r[metric] for r in rows]
        ax.bar(names, [v if v is not None else 0 for v in values], color=["#6150b5", "#4a8986", "#ba6c40", "#557497"])
        for index, value in enumerate(values):
            ax.text(index, (value or 0) + .015, f"{value:.4f}" if value is not None else "Chưa kết luận", ha="center")
        ax.set(title=f"DỮ LIỆU MÔ PHỎNG — {metric.upper()}", ylim=(0, 1), ylabel=metric.upper())
        fig.text(.5, .01, "Công cụ học thuật, không phải khuyến nghị đầu tư. Không đặt lệnh.", ha="center", fontsize=8)
        fig.tight_layout(rect=(0, .04, 1, 1))
        fig.savefig(out / f"{metric}.png", dpi=160)
        plt.close(fig)
    return summary
