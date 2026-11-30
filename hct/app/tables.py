"""One native interactive table presentation; never modify inputs/CSV data."""
import pandas as pd
import streamlit as st
from .palette import COLORS
from .strings_vi import TEXT as T, HELP
from .help_texts import column_help,LABELS,COMPACT_LABELS

EMPTY='—'


def missing(value):
    if isinstance(value,(list,tuple,dict)):
        return False
    return pd.isna(value) or (isinstance(value,str) and value.strip().lower() in ('','none','nan','nat','<na>'))


def display_frame(frame):
    frame=frame.copy()
    for column in frame:
        if column in ('Q','R','T','D (phút)','S','ΔS',T['official_s'],T['preview_s']):
            frame[column]=pd.to_numeric(frame[column],errors='coerce')
        elif not pd.api.types.is_numeric_dtype(frame[column]):
            frame[column]=frame[column].map(lambda value:EMPTY if missing(value) else ' / '.join(f'{x:.3f}' for x in value) if isinstance(value,(list,tuple)) else str(value) if isinstance(value,dict) else value)
    return frame


def table_style(frame, *, low=None, high=None, selected=(), best=False):
    display=display_frame(frame)
    def paint(data):
        styles=pd.DataFrame('',index=data.index,columns=data.columns)
        for n,index in enumerate(data.index):
            background='#FFFEFD' if n%2==0 else '#F8F7FA'
            if n in selected:
                background='#E6D7F5'
            elif 'Cảnh báo' in data and not missing(data.at[index,'Cảnh báo']) and data.at[index,'Cảnh báo']!=EMPTY:
                background='#FFF0F1'
            for col in data:
                value=data.at[index,col]
                css=f'background-color:{background};color:{COLORS["ink"]};'
                if missing(value) or value==EMPTY:
                    css='background-color:#F3F0F5;color:#9D91A8;font-style:italic;'
                elif col=='Mã':
                    css+='font-weight:700;'
                elif col=='Phía':
                    css+='background-color:'+('#EEE3FB;color:#6C3FA9;' if 'Trần' in str(value) else '#FDEBD9;color:#9A5C28;')
                elif col=='Mức':
                    color=COLORS['low'] if 'Mỏng' in str(value) else COLORS['middle'] if 'Vừa' in str(value) else COLORS['high']
                    css+=f'background-color:{color};font-weight:600;'
                elif col in ('Cảnh báo','Lý do','Ghi chú'):
                    css+='background-color:'+('#FBE6E9;color:#AC4055;' if col=='Cảnh báo' else '#FFF0CF;color:#806023;' if 'tin cậy' in str(value).lower() else '#EDE8F1;color:#75657F;')
                elif col=='ΔS' and isinstance(value,(int,float)):
                    css+=f'color:{"#347C68" if value>0 else COLORS["alert"] if value<0 else COLORS["muted"]};'
                elif col=='S' and isinstance(value,(int,float)) and low is not None and high is not None:
                    css+=f'background-color:{COLORS["low"] if value<low else COLORS["middle"] if value<high else COLORS["high"]};'
                styles.at[index,col]=css
        if best:
            for col,ascending in ((T['auc'],False),(T['brier'],True)):
                if col in data:
                    numbers=pd.to_numeric(data[col].str.replace(',','.',regex=False) if data[col].dtype==object else data[col],errors='coerce')
                    optimum=numbers.min() if ascending else numbers.max()
                    for index in data.index[numbers.eq(optimum)]:
                        styles.at[index,col]='background-color:#DDEFE7;color:#285D4B;font-weight:700;'
        return styles
    formats={col:'{:,.0f}' if col=='Q' else '{:.3f}' if col in ('R','T') else '{:.1f}' if col in ('S',T['official_s'],T['preview_s']) and pd.api.types.is_numeric_dtype(display[col]) else '{:.0f} phút' if col=='D (phút)' else '{:+.2f}' if col=='ΔS' else '{:.4f}' if pd.api.types.is_float_dtype(display[col]) else '{}' for col in display}
    def format_value(value,pattern,column):
        if missing(value) or value==EMPTY:
            return EMPTY
        try:
            if column in ('Giá trị','Số quan sát','Số cụm','Số cảnh báo','Cửa sổ (phút)') and isinstance(value,(int,float)) and float(value).is_integer():
                return f'{value:,.0f}'
            if column in ('Độ chính xác vỡ trong 15 phút','Tỷ lệ hàng chờ vỡ trong 15 phút sau cảnh báo','Tỷ lệ nền'):
                return f'{value:.1%}'.replace('.',',')
            if column=='Báo trước trung bình (phút)':
                return f'{value:.1f} phút'.replace('.',',')
            return pattern.format(value)
        except (ValueError,TypeError):
            return str(value)
    return display.style.apply(paint,axis=None).format({col:lambda value,p=pattern,c=col:format_value(value,p,c) for col,pattern in formats.items()},na_rep=EMPTY)


def render_table(frame, *, key=None, low=None, high=None, best=False, column_config=None, note='generic', all_rows=False, **kwargs):
    if frame.empty:
        st.info('Không có dòng dữ liệu phù hợp. Hãy đổi mốc hoặc bộ lọc.',icon='🔎')
        from .ux import note_html
        st.markdown(note_html('table',note),unsafe_allow_html=True)
        return None
    selection=st.session_state.get(key,{}) if key else {}
    selected=selection.get('selection',{}).get('rows',[]) if hasattr(selection,'get') else []
    if hasattr(selection,'get') and selection.get('selection',{}).get('cells'):
        selected=[selection['selection']['cells'][0][0]]
    styled=table_style(frame,low=low,high=high,selected=selected,best=best)
    config={
        'Q':st.column_config.NumberColumn(format='localized',help=HELP['q'],alignment='right'),
        'R':st.column_config.NumberColumn(format='%.3f',help=HELP['r'],alignment='right'),
        'T':st.column_config.NumberColumn(format='%.3f',help=HELP['t'],alignment='right'),
        'D (phút)':st.column_config.NumberColumn(format='%d phút',help=HELP['d'],alignment='right'),
        'ΔS':st.column_config.NumberColumn(format='%+.2f',help=HELP['delta_s'],alignment='right'),
        'S':st.column_config.ProgressColumn(min_value=0,max_value=100,format='%.1f',color=COLORS['CEIL'],help=HELP['s']),
    }
    config.update(column_config or {})
    for label in frame.columns:
        if label not in config:
            config[label]=st.column_config.Column(help=column_help(label))
        if label in LABELS:
            config[label]['label']=COMPACT_LABELS[label]
            config[label]['help']=LABELS[label]+'. '+column_help(label)
        widths={'Mã':55,'Phía':75,'Q':120,'R':125,'T':105,'D (phút)':110,'S':125,'Mức':75,'ΔS':110,'Cảnh báo':130}
        if label in widths: config[label]['width']=widths[label]
    full_height=36*(len(frame)+1)+12
    kwargs['height']=full_height if all_rows or len(frame)<=12 else kwargs.get('height',360)
    if len(frame)>12 and not all_rows: st.caption('Cuộn để xem thêm')
    result=st.dataframe(styled,hide_index=True,width='stretch',row_height=36,placeholder=EMPTY,
                        key=key,column_config=config,**kwargs)
    from .ux import note_html
    st.markdown(note_html('table',note),unsafe_allow_html=True)
    return result
