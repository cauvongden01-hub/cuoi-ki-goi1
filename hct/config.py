"""Load YAML configuration and optional environment secrets without logging."""
from copy import deepcopy
from pathlib import Path
import os
import yaml

DEFAULT_CONFIG = Path(__file__).resolve().parents[1] / "config.yaml"
SECRET_NAMES = ("SSI_CONSUMER_ID", "SSI_CONSUMER_SECRET")


def load_env(path=".env"):
    path = Path(path)
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:]
        key, sep, value = line.partition("=")
        if sep and key.strip() in SECRET_NAMES:
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
                value = value[1:-1]
            os.environ.setdefault(key.strip(), value)


def _merge(base, overrides):
    for key, value in overrides.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            _merge(base[key], value)
        else:
            base[key] = value
    return base


def load_config(path=None, env_path=None, *, with_env=False):
    with DEFAULT_CONFIG.open(encoding="utf-8") as stream:
        config = yaml.safe_load(stream)
    if path is not None:
        with Path(path).open(encoding="utf-8") as stream:
            overrides = yaml.safe_load(stream) or {}
        if not isinstance(overrides, dict):
            raise ValueError("Cấu hình YAML phải là một ánh xạ")
        config = _merge(deepcopy(config), overrides)
    if with_env or env_path is not None:
        load_env(Path(path).parent / ".env" if env_path is None and path else (env_path or DEFAULT_CONFIG.parent / ".env"))
    return config
