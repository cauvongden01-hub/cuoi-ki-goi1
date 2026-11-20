"""Local decorative artwork only; no remote requests or data visualizations."""
import base64
from pathlib import Path

import streamlit as st


ASSET_DIR = Path(__file__).resolve().parent / "assets"
ARTWORK = {"background": "market-background", "chapter_1": "bull-bear-header"}
MIME_TYPES = {".webp": "image/webp", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}


@st.cache_data(show_spinner=False)
def _encoded_image(path, modified, size):
    """File signature invalidates the cache when a local design asset changes."""
    image = Path(path)
    payload = base64.b64encode(image.read_bytes()).decode("ascii")
    return f"data:{MIME_TYPES[image.suffix]};base64,{payload}"


def artwork_uri(name):
    """Missing artwork is optional: preserve the functional gradient layout."""
    stem = ARTWORK[name]
    for extension in MIME_TYPES:
        path = ASSET_DIR / (stem + extension)
        if path.is_file():
            info = path.stat()
            return _encoded_image(str(path), info.st_mtime_ns, info.st_size)
    return None
