"""Check the existing independent golden, without changing any model setting."""
import json
from pathlib import Path
import sqlite3


def check_golden(summary, db, golden_path):
    golden = json.loads(Path(golden_path).read_text(encoding='utf-8'))
    for key in ('train_days', 'test_days', 'n_train_obs', 'n_test_obs', 'n_test_pos'):
        if summary[key] != golden[key]:
            raise ValueError(f'Golden không khớp: {key}')
    for key in ('q33', 'q67', 'dS_p10'):
        if abs(summary[key] - golden[key]) > 1e-4:
            raise ValueError(f'Golden không khớp: {key}')
    for name, reference in [('S', 'S_platt'), ('raw_Q', 'raw_Q_platt'),
                            ('imbalance3', 'imbalance3_platt'), ('logit_RTD', 'logit_RTD')]:
        for metric, tolerance in [('auc', 1e-4 if name == 'S' else .02), ('brier', .01)]:
            if abs(summary['models'][name][metric] - golden['models'][reference][metric]) > tolerance:
                raise ValueError(f'Golden không khớp: {name}/{metric}')
    current = summary['models']['S']
    if current['n_clusters'] != golden['n_clusters']:
        raise ValueError('Golden không khớp: số cụm')
    for actual, expected in zip([current['ci_low'], current['ci_high']], golden['S_auc_ci95']):
        if abs(actual - expected) > 1e-8:
            raise ValueError('Golden không khớp: khoảng tin cậy S')
    with sqlite3.connect(Path(db).resolve().as_uri() + '?mode=ro', uri=True) as conn:
        stats = dict(conn.execute('SELECT metric,SUM(value) FROM data_quality GROUP BY metric'))
    for key, expected in golden['stats'].items():
        if stats.get(key) != expected:
            raise ValueError(f'Golden không khớp: {key}')
    return {'golden': 'PASS', 'n_train_obs': summary['n_train_obs'],
            'n_test_obs': summary['n_test_obs'], 'n_test_pos': summary['n_test_pos'],
            'auc_S': current['auc']}
