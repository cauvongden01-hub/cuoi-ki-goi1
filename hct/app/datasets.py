"""Choose existing derived databases in the UI; never copy or rebuild data."""
import json
from pathlib import Path
import streamlit as st
from .strings_vi import TEXT as T


def saved_verifications(root):
    result = {}
    for manifest in sorted((Path(root)/'data').glob('official_real_*/manifest.json'), reverse=True):
        db = manifest.parent/'hct_official.db'
        try:
            info = json.loads(manifest.read_text(encoding='utf-8'))
            if info.get('status') != 'complete' or not db.is_file():
                continue
            days = sorted(info['requested_days'])
            label = f"Kiểm chứng đã lưu · {days[0]} → {days[-1]}"
            if label in result:
                continue
            result[label] = db.resolve()
        except (OSError, ValueError, KeyError, IndexError):
            continue
    return result


def reset_dataset():
    for key in ('session_day','moment','detail_symbol','compare_symbols','pending_symbol',
                'pending_chapter','playback_day','live_refresh_at'):
        st.session_state.pop(key, None)
    st.session_state['view_mode'] = T['replay_mode']
    st.session_state['playing'] = False


def dataset_picker(root, current, *, explicit=False, live_path=None):
    current = Path(current).resolve()
    archives = saved_verifications(root)
    # An existing HCT_DB override may already point at an archive; still offer
    # the configured live DB rather than listing the same archive twice.
    live = Path(live_path).resolve() if live_path is not None and current in archives.values() else current
    choices = {'Dữ liệu đang theo dõi': live, **archives}
    labels = list(choices)
    default = next((label for label,path in choices.items() if path==current), labels[0]) if explicit else labels[1] if len(labels)>1 else labels[0]
    if st.session_state.get('dataset_source') not in choices:
        st.session_state['dataset_source'] = default
    with st.sidebar:
        selected = st.radio('Bộ dữ liệu', labels, key='dataset_source', on_change=reset_dataset)
        st.caption('Chọn bộ kiểm chứng để xem các phiên đã lưu; dữ liệu đang theo dõi dành cho cập nhật trực tiếp.')
    return choices[selected], selected != labels[0]
