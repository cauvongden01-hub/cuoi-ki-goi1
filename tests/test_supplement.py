"""Paired resampling uses identical cluster draws and never refits."""
import numpy as np
import pytest
from hct.analytics.supplement import BASELINES, paired_auc_intervals


def test_paired_clusters_match_explicit_reference_with_ties():
    rows = [dict(trading_date=day, symbol=symbol, y=y) for day, symbol, y in
            [('d1','A',0), ('d1','A',1), ('d1','B',0), ('d2','A',1), ('d2','A',0)]]
    s = [0, 1, 1, 2, 0]
    b = [2, 1, 0, 1, 0]
    predictions = dict(S=s, raw_Q=b, imbalance3=s, logit_RTD=b)
    actual = paired_auc_intervals(rows, predictions)
    # Independent pairwise AUC definition, explicit clusters including unequal sizes.
    def reference_auc(values, labels):
        pairs = [(values[i], values[j]) for i,y in enumerate(labels) if y==1
                 for j,z in enumerate(labels) if z==0]
        return sum((a>v)+.5*(a==v) for a,v in pairs)/len(pairs) if pairs else None
    rng = np.random.default_rng(42)
    differences = []
    for _ in range(1000):
        ids = [i for group in rng.choice(3,3) for i in [[0,1],[2],[3,4]][group]]
        labels = [rows[i]['y'] for i in ids]
        a = reference_auc([s[i] for i in ids], labels)
        if a is not None:
            differences.append(a-reference_auc([b[i] for i in ids], labels))
    expected = np.percentile(differences,[2.5,97.5])
    for row in (actual[0],actual[2]):
        assert [row['ci_low'],row['ci_high']] == pytest.approx(expected)
        assert row['n_valid']==len(differences)
        assert row['n_valid']+row['n_undefined']==1000
    assert actual[1]['delta_auc']==actual[1]['ci_low']==actual[1]['ci_high']==0
    assert actual == paired_auc_intervals(rows,predictions)


def test_single_class_draws_are_undefined_not_redrawn():
    rows = [dict(trading_date='d',symbol=str(i),y=i) for i in (0,1)]
    predictions = {name:[0,1] for name in ('S',*BASELINES)}
    result = paired_auc_intervals(rows,predictions)
    assert all(0 < row['n_undefined'] < 1000 and row['ci_low']==row['ci_high']==0 for row in result)
    for row in rows:
        row['y']=1
    result = paired_auc_intervals(rows,predictions)
    assert all(row['n_valid']==0 and row['ci_low'] is None and row['delta_auc'] is None for row in result)


def test_rejects_missing_predictions():
    with pytest.raises(ValueError,match='cùng độ dài'):
        paired_auc_intervals([dict(trading_date='d',symbol='A',y=1)],
                             {name:[] for name in ('S',*BASELINES)})
