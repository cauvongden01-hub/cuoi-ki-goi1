"""Restored chapter frame, native journey navigation and optional local media."""
from pathlib import Path
import pytest
import streamlit as st
from hct.app.background import background_path,background_html
from hct.app.main import TABS,GLOSSARY,CHAPTER_LABELS
from tests.test_ui import run_app


def test_gif_is_served_byte_identical_at_original_speed(tmp_path,monkeypatch):
    import re
    from hct.app import background
    source=Path('assets/bg/bg.gif')
    monkeypatch.setattr(background,'STATIC_DIR',tmp_path/'static')
    before=source.read_bytes()
    monkeypatch.setattr(background,'BACKGROUND_DIR',tmp_path)
    (tmp_path/'bg.gif').write_bytes(before)
    markup=background.background_html()
    url=re.search(r'<img[^>]+src="([^"]+)"',markup).group(1)
    assert (tmp_path/'static'/Path(url).name).read_bytes()==before
    assert '<picture' in markup and 'prefers-reduced-motion: reduce' in markup
    assert source.read_bytes()==before


def test_journey_cycles_keep_date_and_symbol_and_glossary(demo_run,monkeypatch):
    app=run_app(demo_run['db'],monkeypatch)
    symbol=app.selectbox(key='detail_symbol').options[-1].split(' · ')[0]
    app.selectbox(key='detail_symbol').select(symbol).run()
    day=app.selectbox(key='session_day').value
    for chapter in (TABS[1],TABS[2],TABS[0]):
        app.button(key='continue_chapter').click().run()
        assert not app.exception and not app.error
        assert app.session_state['chapter']==chapter
        assert app.selectbox(key='session_day').value==day
        assert app.selectbox(key='detail_symbol').value==symbol
        from hct.app.editorial import STORIES
        assert any(STORIES[TABS.index(chapter)]['lead'] in m.value for m in app.markdown)
    app.button(key='nav_2').click().run()
    app.button(key='open_glossary').click().run()
    assert app.session_state['chapter']==GLOSSARY
    from hct.app.glossary import GLOSSARY_TABS
    assert tuple(tab.label for tab in app.tabs)==GLOSSARY_TABS
    assert app.session_state['detail_symbol']==symbol
    app.button(key='continue_chapter').click().run()
    assert app.session_state['chapter']==TABS[2]
    assert app.selectbox(key='session_day').value==day
    assert app.selectbox(key='detail_symbol').value==symbol
    assert [app.button(key=f'nav_{i}').label for i in range(3)]==list(CHAPTER_LABELS)
    assert not any(t.label in TABS for t in app.tabs)


@pytest.mark.parametrize('extension',['gif','webm','mp4'])
def test_background_formats_are_local_optional_and_noninteractive(tmp_path,monkeypatch,extension):
    from hct.app import background
    source=tmp_path/'media';source.mkdir()
    if extension=='gif':
        from PIL import Image
        Image.new('RGB',(12,8),(120,100,170)).save(source/'bg.gif')
    else:
        (source/('bg.'+extension)).write_bytes(b'fake media for markup test')
    monkeypatch.setattr(background,'BACKGROUND_DIR',source)
    monkeypatch.setattr(background,'STATIC_DIR',tmp_path/'static')
    markup=background_html()
    assert '/app/static/background-' in markup
    assert 'aria-hidden="true"' in markup
    if extension=='gif':
        assert '<img' in markup and '<video' not in markup
        assert '<picture' in markup and 'prefers-reduced-motion: reduce' in markup
        from PIL import Image,ImageChops
        poster=next((tmp_path/'static').glob('*-poster.png'))
        with Image.open(source/'bg.gif') as original,Image.open(poster) as still:
            assert ImageChops.difference(original.convert('RGBA'),still.convert('RGBA')).getbbox() is None
    else:
        assert '<video' in markup
        assert all(flag in markup for flag in ('autoplay','loop','muted','playsinline','preload="auto"'))
    assert not list((tmp_path/'static').glob('*.db'))
    assert 'src=' not in background_html(False)


def test_background_priority_and_fallback(tmp_path,monkeypatch):
    from hct.app import background
    monkeypatch.setattr(background,'BACKGROUND_DIR',tmp_path)
    assert background_path() is None and 'static' in background_html()
    for ext in ('mp4','webm','gif'):
        (tmp_path/('bg.'+ext)).write_bytes(b'fixture')
        assert background_path().suffix=='.'+ext


def test_background_toggle_keeps_business_state(demo_run,monkeypatch):
    app=run_app(demo_run['db'],monkeypatch)
    moment=app.select_slider(key='moment').value
    assert app.toggle(key='motion_enabled').value
    app.toggle(key='motion_enabled').set_value(False).run()
    assert not app.exception and not app.error
    assert app.select_slider(key='moment').value==moment
    assert any('hct-motion-layer static' in e.proto.body for e in app.get('html'))
    css=Path('hct/app/design_system.py').read_text(encoding='utf-8')
    assert 'prefers-reduced-motion:reduce' in css and 'pointer-events:none' in css
