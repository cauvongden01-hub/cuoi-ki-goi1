"""Local decorative artwork only; no remote requests or data visualizations."""
from pathlib import Path

import streamlit as st


ASSET_DIR = Path(__file__).resolve().parent / "assets"
ARTWORK = {"background": "market-background", "chapter_1": "bull-bear-header", "illustrations": "illustration-sheet"}
MIME_TYPES = {".webp": "image/webp", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}


def artwork_path(name):
    """Resolve only the application's named local design assets."""
    stem = ARTWORK[name]
    for extension in MIME_TYPES:
        path = ASSET_DIR / (stem + extension)
        if path.is_file():
            return path
    return None


def artwork_uri(name):
    """Missing artwork is optional: preserve the functional gradient layout."""
    path = artwork_path(name)
    if path is None:
        return None
    info = path.stat()
    from .background import _publish,STATIC_DIR
    return _publish(str(path), info.st_mtime_ns, info.st_size,str(STATIC_DIR))
