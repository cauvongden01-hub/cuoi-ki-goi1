"""UTF-8 tables and standalone figures carrying the stored source identity."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from .evaluate import DISCLAIMER, LIMITATION
from hct.data.provenance import source_label


def export_database(db, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(Path(db))) as conn:
        model = conn.execute("SELECT params_json,config_json FROM models ORDER BY model_id LIMIT 1").fetchone()
        if not model or "evaluation" not in json.loads(model[0]):
            raise ValueError("Chưa có kết quả. Hãy chạy evaluate trước export")
        summary = json.loads(model[0])["evaluation"]
        cfg = json.loads(model[1])
        label = source_label(cfg.get('source'))
        if summary.get('source')!=label:
            raise ValueError('Nguồn kết quả khác model; hãy chạy evaluate trước export')
        for table in ("scores", "observations", "eval_results", "data_quality"):
            frame = pd.read_sql_query(f"SELECT * FROM {table} ORDER BY 1,2,3", conn)
            frame.insert(0, "nguon", label)
            frame.to_csv(out / f"{table}.csv", index=False, encoding="utf-8-sig")
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "README.txt").write_text(label + "\n" + summary["conclusion"] + "\n" + LIMITATION + "\n" + DISCLAIMER + "\nCI bootstrap AUC 95% chỉ cho S theo đặc tả (cụm ngày × mã); không có CI cho các phương án khác. Nhóm <20 quan sát: chưa kết luận.\n" + json.dumps(cfg['validation']['bootstrap'],ensure_ascii=False) + '\n', encoding="utf-8")
    for metric in ("auc", "brier"):
        rows = list(summary["models"].values())
        fig, ax = plt.subplots(figsize=(8, 4.5))
        names, values = [r["name"] for r in rows], [r[metric] for r in rows]
        ax.bar(names, [v if v is not None else float('nan') for v in values], color=["#6150b5", "#4a8986", "#ba6c40", "#557497"])
        ax.set_xlim(-.6,len(names)-.4)
        for index, value in enumerate(values):
            ax.text(index, (value or 0) + .015, f"{value:.4f}" if value is not None else "Chưa kết luận", ha="center")
        ax.set(title=f"{label} — {metric.upper()}", ylim=(0, 1), ylabel=metric.upper())
        fig.text(.5, .01, "Công cụ học thuật, không phải khuyến nghị đầu tư. Không đặt lệnh.", ha="center", fontsize=8)
        fig.tight_layout(rect=(0, .04, 1, 1))
        fig.savefig(out / f"{metric}.png", dpi=160)
        plt.close(fig)
    export_details(conn_path=db, out=out, summary=summary, label=label)
    return summary


def export_details(conn_path, out, summary, label):
    """Presentation only: export existing metrics without recomputing/tuning."""
    def write(name, records):
        frame=pd.DataFrame(records)
        frame.insert(0,'nguon',label)
        frame.to_csv(out/name,index=False,encoding='utf-8-sig')
        return frame
    records=[]
    for scope,methods in summary['groups'].items():
        for method in methods:
            note=method['note']
            status='chưa kết luận (<20 quan sát)' if note=='chua_ket_luan' else 'không tính được' if method['auc'] is None else 'khoảng tin cậy thiếu tin cậy (<20 cụm)' if note else ''
            records.append({'scope':scope,**method,'status':status})
    write('metrics_by_group.csv',records)
    write('model_comparison.csv',[row for row in records if row['scope']=='all'])
    write('alerts.csv',[summary['alert']])
    write('sensitivity.csv',summary['sensitivity'])
    with closing(sqlite3.connect(conn_path)) as conn:
        observed=pd.read_sql_query('SELECT trading_date,side,COUNT(*) n_events,COUNT(DISTINCT symbol) n_symbols,SUM(y) n_positive FROM observations GROUP BY trading_date,side ORDER BY trading_date,side',conn)
    observed['split']=observed['trading_date'].map(lambda day:'train' if day in summary['train_days'] else 'test')
    write('observation_counts.csv',observed.to_dict('records'))
    for metric in ('auc','brier'):
        scopes=list(summary['groups'])
        rows=[next(row for row in summary['groups'][scope] if row['name']=='S') for scope in scopes]
        values=[row[metric] for row in rows]
        fig,ax=plt.subplots(figsize=(12,5))
        bars=ax.bar(scopes,[value if value is not None else float('nan') for value in values],color='#8656bd')
        ax.set_xlim(-.6,len(scopes)-.4)
        for i,(bar,row,value) in enumerate(zip(bars,rows,values)):
            if value is None:
                ax.text(i,.02,'chưa kết luận' if row['n_events']<20 else 'không tính được',rotation=90,ha='center',fontsize=8)
            elif metric=='auc' and row['ci_low'] is not None:
                ax.errorbar(i,value,yerr=[[max(0,value-row['ci_low'])],[max(0,row['ci_high']-value)]],fmt='none',color='#46375b',capsize=3)
        ax.set(title=f'{label} — S theo phía/mốc (test)',ylabel=metric.upper(),ylim=(0,1))
        ax.tick_params(axis='x',rotation=45)
        fig.text(.5,.01,DISCLAIMER,ha='center',fontsize=8)
        fig.tight_layout(rect=(0,.04,1,1))
        fig.savefig(out/f'{metric}_by_scope.png',dpi=160)
        plt.close(fig)
    variants=summary['sensitivity']
    if variants:
        fig,ax=plt.subplots(figsize=(10,5))
        ax.plot([row['name'] for row in variants],[row['auc'] if row['auc'] is not None else float('nan') for row in variants],marker='o',label='S')
        ax.plot([row['name'] for row in variants],[row['raw_Q_auc'] if row['raw_Q_auc'] is not None else float('nan') for row in variants],marker='s',label='raw_Q')
        ax.set(title=f'{label} — độ nhạy định trước',ylabel='AUC (test)',ylim=(0,1))
        ax.legend(); ax.tick_params(axis='x',rotation=25)
        fig.text(.5,.01,DISCLAIMER,ha='center',fontsize=8)
        fig.tight_layout(rect=(0,.04,1,1)); fig.savefig(out/'sensitivity.png',dpi=160); plt.close(fig)
