"""Display identity only; package, CLI, database and environment names stay intact."""
from pathlib import Path

BRAND={
    'name':'LimitLock',
    'tagline':'Sức bền của hàng chờ',
    'market':'HOSE',
    'official_title':'Sức mạnh hàng chờ trần/sàn',
    'initial':'L',
}


def page_title():
    return BRAND['name']+' — '+BRAND['tagline']


def logo_path():
    app=Path(__file__).resolve().parent
    return next((p for p in (app.parents[1]/'assets/brand/logo.png',app/'assets/brand/logo.png') if p.is_file()),None)


def logo_url():
    from . import background
    path=logo_path()
    if path is None: return None
    try:
        info=path.stat()
        return background._publish(str(path),info.st_mtime_ns,info.st_size,str(background.STATIC_DIR))
    except OSError:
        return None
