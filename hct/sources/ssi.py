"""Lazy SSI v3 market-data SDK boundary; no SDK import during offline work."""
from dataclasses import dataclass, fields, is_dataclass
from decimal import Decimal
from enum import Enum
import json
import logging
import os

from hct.config import load_env


def plain(value):
    if isinstance(value, Enum):
        return plain(value.value)
    if isinstance(value, Decimal):
        return str(value)
    if is_dataclass(value) and not isinstance(value, type):
        return {field.name: plain(getattr(value, field.name)) for field in fields(value)}
    if isinstance(value, dict):
        return {str(key): plain(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [plain(item) for item in value]
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return {key: plain(item) for key, item in vars(value).items() if not key.startswith('_')}


def encode_message(message):
    # Text supplied by an SDK/test transport is preserved byte-for-byte as text.
    if isinstance(message, str):
        return 'str', message
    kind = type(message).__name__
    body = plain(message)
    return kind, json.dumps({'_type': kind, **body}, ensure_ascii=False)


@dataclass(frozen=True)
class MarketSDK:
    Auth: object
    Data: object
    Stream: object
    Board: object
    config: object


def from_environment(env_path='.env'):
    """Only the explicit collect command calls this function."""
    load_env(env_path)
    key, secret = os.environ.get('SSI_API_KEY'), os.environ.get('SSI_API_SECRET')
    if not key or not secret:
        raise ValueError('Thiếu SSI_API_KEY / SSI_API_SECRET trong biến môi trường hoặc .env')
    # Do not propagate SDK exception text, HTTP bodies, config or tokens to logs.
    sdk_log = logging.getLogger('ssi_sdk')
    sdk_log.handlers = [logging.NullHandler()]
    sdk_log.propagate = False
    sdk_log.setLevel(logging.CRITICAL + 1)
    try:
        from ssi_sdk import Config, Auth, Data, Stream
        from ssi_sdk.enums import Board
        # Market data needs neither an account client ID nor an account key.
        config = Config(api_key=key, api_secret=secret, client_id='',
                        log_level='CRITICAL', auto_reconnect=False, timeout_ms=10000)
    except ImportError:
        raise ValueError('Chưa cài ssi-sdk; chạy pip install ssi-sdk') from None
    except Exception:
        raise ValueError('Không khởi tạo được cấu hình SDK dữ liệu thị trường') from None
    return MarketSDK(Auth, Data, Stream, Board, config)
