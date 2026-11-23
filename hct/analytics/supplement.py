"""Post-result paired cluster bootstrap; read saved observations/model only."""
import argparse
from collections import defaultdict
from contextlib import closing
import csv
import json
from pathlib import Path
import sqlite3
import sys

import numpy as np

from hct.finance.scoring import auc
from .models import probabilities

LABEL = 'bổ sung, thêm sau khi đã thấy kết quả'
BASELINES = ('raw_Q', 'imbalance3', 'logit_RTD')


def paired_auc_intervals(rows, predictions, *, B=1000, seed=42):
    """Resample whole (day,symbol) clusters once per draw for all methods.

    Single-class draws have undefined AUC and are omitted, never redrawn.
    Predictions are frozen; no fitting occurs within or before a draw.
    """
    if B < 1:
        raise ValueError('B phải dương')
    if any(len(predictions[name]) != len(rows) for name in ('S', *BASELINES)):
        raise ValueError('Dự đoán và quan sát phải cùng độ dài')
    clusters = defaultdict(list)
    for index, row in enumerate(rows):
        clusters[(row['trading_date'], row['symbol'])].append(index)
    groups = list(clusters.values())
    labels = [row['y'] for row in rows]
    point = {name: auc(predictions[name], labels) for name in ('S', *BASELINES)}
    differences = {name: [] for name in BASELINES}
    rng = np.random.default_rng(seed)
    if groups:
        for _ in range(B):
            indices = [i for g in rng.choice(len(groups), len(groups)) for i in groups[g]]
            y = [labels[i] for i in indices]
            a_s = auc([predictions['S'][i] for i in indices], y)
            if a_s is None:
                continue
            for name in BASELINES:
                a_b = auc([predictions[name][i] for i in indices], y)
                differences[name].append(a_s - a_b)
    result = []
    for name in BASELINES:
        values = differences[name]
        low, high = map(float, np.percentile(values, [2.5, 97.5])) if values else (None, None)
        result.append(dict(analysis=LABEL, scope='test_all', baseline=name,
                           auc_s=point['S'], auc_baseline=point[name],
                           delta_auc=point['S']-point[name] if point['S'] is not None else None,
                           ci_low=low, ci_high=high, B=B, seed=seed,
                           n_valid=len(values), n_undefined=B-len(values),
                           n_events=len(rows), n_clusters=len(groups),
                           note='chưa kết luận' if low is None or low <= 0 <= high else
                                'CI không chứa 0; phân tích bổ sung',
                           limitation='dưới 20 cụm; CI thiếu tin cậy' if len(groups)<20 else ''))
    return result


def export_supplement(db, out):
    # mode=ro prevents any change to observations, parameters or main results.
    with closing(sqlite3.connect(Path(db).resolve().as_uri()+'?mode=ro', uri=True)) as conn:
        conn.row_factory = sqlite3.Row
        conn.execute('PRAGMA query_only=ON')
        model = conn.execute('SELECT model_id,config_json,params_json FROM models ORDER BY model_id LIMIT 1').fetchone()
        if model is None:
            raise ValueError('Cần mô hình và kết quả chính đã lưu')
        cfg, params = json.loads(model['config_json']), json.loads(model['params_json'])
        official = params['evaluation']
        rows = [dict(row) for row in conn.execute('SELECT * FROM observations ORDER BY trading_date,symbol,slot')
                if row['trading_date'] in official['test_days']]
    predictions = {'S': [row['s'] for row in rows]}
    predictions.update({name: probabilities(params['calibrators'][name], rows, name) for name in BASELINES})
    result = paired_auc_intervals(rows, predictions)
    # Fail closed if saved observations/model do not reproduce the main AUCs.
    if len(rows) != official['n_test_obs']:
        raise ValueError('Số quan sát khác kết quả chính')
    for row in result:
        if row['auc_s'] != official['models']['S']['auc'] or row['auc_baseline'] != official['models'][row['baseline']]['auc']:
            raise ValueError('AUC từ model đã lưu khác kết quả chính')
        row.update(source=cfg['source'], model_id=model['model_id'],
                   train_days=';'.join(official['train_days']), test_days=';'.join(official['test_days']))
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(result[0]))
        writer.writeheader()
        writer.writerows(result)
    return result


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=LABEL)
    parser.add_argument('--db', required=True)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    print(json.dumps(export_supplement(args.db, args.out), ensure_ascii=False, indent=2))
