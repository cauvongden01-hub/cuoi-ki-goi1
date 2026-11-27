"""Optional local decorative media. No timers, network requests, or DB access."""
import hashlib
import html
from pathlib import Path
import streamlit as st

BACKGROUND_DIR = Path(__file__).resolve().parents[2] / 'assets' / 'bg'
STATIC_DIR = Path(__file__).resolve().parent / 'static'
FORMATS = ('.gif', '.webm', '.mp4')


def background_path(directory=None):
    directory = Path(directory) if directory is not None else BACKGROUND_DIR
    return next((directory / ('bg' + ext) for ext in FORMATS
                 if (directory / ('bg' + ext)).is_file()), None)


@st.cache_data(show_spinner=False)
def _publish(filename, modified, size, static_directory):
    payload = Path(filename).read_bytes()
    name = 'background-' + hashlib.sha256(payload).hexdigest()[:12] + Path(filename).suffix
    destination = Path(static_directory) / name
    destination.parent.mkdir(parents=True, exist_ok=True)
    if not destination.exists():
        destination.write_bytes(payload)
    return '/app/static/' + name


def background_html(enabled=True):
    path = background_path()
    if not enabled or path is None:
        return '<div class="hct-motion-layer static" aria-hidden="true"></div>'
    info = path.stat()
    url = html.escape(_publish(str(path), info.st_mtime_ns, info.st_size, str(STATIC_DIR)), quote=True)
    if path.suffix == '.gif':
        media = f'<img class="hct-motion-media" src="{url}" alt="" loading="eager">'
    else:
        mime = 'video/webm' if path.suffix == '.webm' else 'video/mp4'
        media = (f'<video class="hct-motion-media" autoplay loop muted playsinline preload="auto">'
                 f'<source src="{url}" type="{mime}"></video>')
    return '<div class="hct-motion-layer" aria-hidden="true">' + media + '<div class="hct-motion-overlay"></div></div>'
