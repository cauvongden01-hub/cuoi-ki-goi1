"""Optional local decorative media. No timers, network requests, or DB access."""
import hashlib
import html
from pathlib import Path
import streamlit as st

BACKGROUND_DIR = Path(__file__).resolve().parents[2] / 'assets' / 'bg'
STATIC_DIR = Path(__file__).resolve().parent / 'static'
FORMATS = ('.gif', '.webm', '.mp4')


def gif_speed(payload, multiplier=10):
    """Only patch GIF delay fields; compressed pixels/palettes remain byte-identical."""
    if payload[:6] not in (b'GIF87a',b'GIF89a'):
        raise ValueError('Invalid GIF header')
    result=bytearray(payload)
    packed=payload[10]
    position=13+(3*(2**((packed&7)+1)) if packed&128 else 0)
    original_ticks=fast_ticks=0
    def skip_blocks(start):
        while payload[start]:
            start+=1+payload[start]
        return start+1
    while position<len(payload):
        marker=payload[position]
        if marker==0x3b:
            break
        if marker==0x21:
            if payload[position+1]==0xf9:
                if payload[position+2]!=4:
                    raise ValueError('Invalid GIF control block')
                delay=int.from_bytes(payload[position+4:position+6],'little')
                original_ticks+=delay
                target=(original_ticks+multiplier//2)//multiplier
                result[position+4:position+6]=(target-fast_ticks).to_bytes(2,'little')
                fast_ticks=target
            position=skip_blocks(position+2)
        elif marker==0x2c:
            packed=payload[position+9]
            position+=10+(3*(2**((packed&7)+1)) if packed&128 else 0)
            position=skip_blocks(position+1)
        else:
            raise ValueError('Invalid GIF block')
    return bytes(result)


@st.cache_data(show_spinner=False)
def _gif_fast(filename,modified,size,static_directory):
    payload=Path(filename).read_bytes()
    name='background-'+hashlib.sha256(payload).hexdigest()[:12]+'-10x.gif'
    destination=Path(static_directory)/name
    destination.parent.mkdir(parents=True,exist_ok=True)
    if not destination.exists():
        destination.write_bytes(gif_speed(payload))
    return '/app/static/'+name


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


@st.cache_data(show_spinner=False)
def _gif_poster(filename, modified, size, static_directory):
    """Lossless first frame for browsers requesting reduced motion."""
    from PIL import Image
    payload = Path(filename).read_bytes()
    name = 'background-' + hashlib.sha256(payload).hexdigest()[:12] + '-poster.png'
    destination = Path(static_directory) / name
    destination.parent.mkdir(parents=True, exist_ok=True)
    if not destination.exists():
        with Image.open(filename) as gif:
            gif.seek(0)
            gif.convert('RGBA').save(destination,format='PNG')
    return '/app/static/' + name


def background_html(enabled=True):
    path = background_path()
    if not enabled or path is None:
        return '<div class="hct-motion-layer static" aria-hidden="true"></div>'
    info = path.stat()
    url = html.escape(_publish(str(path), info.st_mtime_ns, info.st_size, str(STATIC_DIR)), quote=True)
    if path.suffix == '.gif':
        url=html.escape(_gif_fast(str(path),info.st_mtime_ns,info.st_size,str(STATIC_DIR)),quote=True)
        poster=html.escape(_gif_poster(str(path),info.st_mtime_ns,info.st_size,str(STATIC_DIR)),quote=True)
        media = ('<picture class="hct-gif-picture"><source media="(prefers-reduced-motion: reduce)" '
                 f'srcset="{poster}"><img class="hct-motion-media hct-gif-media" src="{url}" alt="" loading="eager"></picture>')
    else:
        mime = 'video/webm' if path.suffix == '.webm' else 'video/mp4'
        media = (f'<video class="hct-motion-media" autoplay loop muted playsinline preload="auto">'
                 f'<source src="{url}" type="{mime}"></video>')
    decoration=f' style="--hct-poster:url({poster})"' if path.suffix=='.gif' else ''
    return '<div class="hct-motion-layer" aria-hidden="true"'+decoration+'>' + media + '<div class="hct-motion-overlay"></div></div>'
