"""Saved validation presentation; no new bootstrap or changed result values."""
import copy
import json
import pandas as pd
from hct.app.views import metric_table
from hct.app.validation_view import cluster_warning, metric_html, main_conclusion, CI_HELP
from hct.app.queries import saved_paired


def methods():
    return [dict(name=name,auc=auc,brier=.1,ci_low=.86 if name=='S' else None,
        ci_high=.98 if name=='S' else None,n_events=160,n_clusters=18,
        note='khoang_tin_cay_thieu_tin_cay') for name,auc in
        [('S',.9296618357487922),('raw_Q',.9046376811594203),('imbalance3',.8769082125603864),('logit_RTD',.9290821256038647)]]


def test_single_cluster_warning_respects_unchanged_boundary_and_rich_ci():
    rows=methods()
    original=copy.deepcopy(rows)
    frame=metric_table(rows)
    assert 'Ghi chú' not in frame
    assert '18 cụm (mã × ngày), dưới ngưỡng 20' in cluster_warning(rows,20)
    markup=metric_html(frame,rows,20)
    assert markup.count('class="hct-ci-badge"')==1
    assert markup.count('title="'+CI_HELP+'"')==3
    assert '[0,860 – 0,980]' in markup and 'tham khảo' in markup
    assert 'Khoảng tin cậy thiếu tin cậy' not in markup
    assert rows==original
    for row in rows:
        row['n_clusters']=20
    assert cluster_warning(rows,20) is None
    assert 'class="hct-ci-badge"' not in metric_html(metric_table(rows),rows,20)


def test_conclusion_uses_saved_evidence_and_does_not_repeat_real_claim_on_mock():
    rows=methods()
    evaluation={'models':{r['name']:r for r in rows},'conclusion':'Kết luận đã lưu'}
    paired=[{'ci_low':-.03,'ci_high':.04} for _ in range(3)]
    assert main_conclusion(evaluation,paired)==('S dự báo tốt (AUC 0,93, cao hơn hẳn mức đoán bừa 0,5) '
        'và tương đương các phương án đơn giản; chưa đủ căn cứ để nói S hơn.')
    assert main_conclusion(evaluation,[])=='Kết luận đã lưu'
    paired[0]['ci_low']=.01
    assert main_conclusion(evaluation,paired)=='Kết luận đã lưu'


def test_saved_paired_rejects_other_sources_splits_and_models(tmp_path,monkeypatch):
    from hct.app import queries
    rows=methods()
    evaluation={'train_days':['a'],'test_days':['b'],'n_test_obs':160,
                'models':{r['name']:r for r in rows}}
    model=pd.DataFrame([dict(model_id='real-test',config_json=json.dumps({'source':'real'}),
                            params_json=json.dumps({'evaluation':evaluation}))])
    monkeypatch.setattr(queries,'table',lambda *args,**kwargs:model)
    folder=tmp_path/'official_real_test'
    folder.mkdir()
    result=[dict(baseline=r['name'],model_id='real-test',source='real',train_days='a',test_days='b',
        n_events=160,auc_s=rows[0]['auc'],auc_baseline=r['auc']) for r in rows[1:]]
    file=folder/'supplement_paired_auc.csv'
    pd.DataFrame(result).to_csv(file,index=False,encoding='utf-8-sig')
    assert len(saved_paired(tmp_path/'hct.db',evaluation,root=tmp_path))==3
    for key,value in [('source','mock'),('model_id','another'),('test_days','c'),('auc_s',.5)]:
        changed=copy.deepcopy(result)
        changed[0][key]=value
        pd.DataFrame(changed).to_csv(file,index=False,encoding='utf-8-sig')
        assert not saved_paired(tmp_path/'hct.db',evaluation,root=tmp_path)


def test_apptest_warning_table_badges_and_native_sorting():
    from streamlit.testing.v1 import AppTest
    app=AppTest.from_string('''
import streamlit as st
from tests.test_validation_presentation import methods
from hct.app.views import metric_table
from hct.app.validation_view import cluster_warning,render_metrics
rows=methods()
st.warning(cluster_warning(rows,20))
render_metrics(metric_table(rows),rows,20)
''').run(timeout=30)
    assert not app.exception
    assert len(app.warning)==1 and '18 cụm' in app.warning[0].value
    assert 'Ghi chú' not in app.dataframe[0].value
    assert len(app.dataframe[0].value)==4
    assert 'tham khảo' in app.get('html')[0].proto.body
