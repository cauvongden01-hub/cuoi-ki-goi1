"""Report source regression tests; all data are generated synthetic fixtures."""
from contextlib import closing
import json
from pathlib import Path
import shutil
import sqlite3
import pytest
from hct.analytics.evaluate import evaluate_database
from hct.analytics.export import export_database
from tests.test_provenance import scored_sources


@pytest.mark.parametrize('source,label',[('mock','DỮ LIỆU MÔ PHỎNG'),('real','DỮ LIỆU THẬT')])
def test_evaluation_and_exports_follow_source(scored_sources,source,label,tmp_path):
    # A synthetic collector double is unmarked; no real DB is opened by this test.
    db=tmp_path/'evaluated.db'
    shutil.copy2(scored_sources[source]['db'],db)
    result=evaluate_database(db,scored_sources[source]['raw'],include_sensitivity=False)
    assert result['source']==label
    assert ('mô phỏng' in result['conclusion'])==(source=='mock')
    out=tmp_path/'report'
    export_database(db,out)
    assert (out/'README.txt').read_text(encoding='utf-8').startswith(label)
    for name in ('scores','observations','eval_results','data_quality','metrics_by_group','model_comparison','observation_counts','alerts'):
        content=(out/(name+'.csv')).read_text(encoding='utf-8-sig')
        assert label in content
        if source=='real':
            assert 'DỮ LIỆU MÔ PHỎNG' not in content
    assert (out/'auc_by_scope.png').exists() and (out/'brier_by_scope.png').exists()
    assert json.loads((out/'summary.json').read_text(encoding='utf-8'))['source']==label


def test_export_rejects_mislabeled_legacy_evaluation(scored_sources,tmp_path):
    db=tmp_path/'legacy.db'
    shutil.copy2(scored_sources['real']['db'],db)
    with closing(sqlite3.connect(db)) as conn,conn:
        params=json.loads(conn.execute('SELECT params_json FROM models').fetchone()[0])
        params['evaluation']={'source':'DỮ LIỆU MÔ PHỎNG'}
        conn.execute('UPDATE models SET params_json=?',(json.dumps(params),))
    with pytest.raises(ValueError,match='Nguồn'):
        export_database(db,tmp_path/'out')


def test_evaluate_rejects_raw_model_source_mismatch(scored_sources,tmp_path):
    db=tmp_path/'mismatch.db'
    shutil.copy2(scored_sources['real']['db'],db)
    with pytest.raises(ValueError,match='Nguồn raw'):
        evaluate_database(db,scored_sources['mock']['raw'],include_sensitivity=False)
