"""T-SEC: source and tracked-input hygiene (never read .env)."""
import ast
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def test_no_secrets_or_execution_endpoints():
    forbidden = {"FC" + "Trading", "new" + "Order", "modify" + "Order", "cancel" + "Order"}
    for path in (ROOT / "hct").rglob("*.py"):
        source = path.read_text(encoding="utf-8")
        assert not re.search(r"(?<![0-9a-fA-F])[0-9a-fA-F]{32}(?![0-9a-fA-F])", source), path
        tree = ast.parse(source)
        for node in ast.walk(tree):
            if isinstance(node, ast.Name):
                assert node.id not in forbidden, path
            if isinstance(node, ast.Attribute):
                assert node.attr not in forbidden, path
        assert "fc-" + "tradeapi" not in source, path
        assert "tools.oracle" not in source and "tools.reference_pipeline" not in source, path


def test_ignore_sensitive_paths():
    patterns = (ROOT / ".gitignore").read_text().splitlines()
    assert all(pattern in patterns for pattern in (".env", "data/", "*.db"))


def test_sdk_boundary_is_market_only_and_offline_runtime_stays_isolated():
    requirements = (ROOT / "requirements.txt").read_text(encoding="utf-8").lower()
    assert 'ssi-sdk' in requirements and 'ssi-fc-data' not in requirements and "signalr" not in requirements
    for path in (ROOT / "hct").rglob("*.py"):
        source = path.read_text(encoding="utf-8")
        assert "fc-data.ssi.com.vn" not in source
        tree = ast.parse(source)
        modules = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                modules.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                modules.append(node.module)
                if node.module.startswith('ssi'):
                    assert path.relative_to(ROOT).as_posix() == 'hct/sources/ssi.py'
                    allowed = {'Config','Auth','Data','Stream'} if node.module=='ssi_sdk' else {'Board'} if node.module=='ssi_sdk.enums' else set()
                    assert {alias.name for alias in node.names} <= allowed
            if isinstance(node, (ast.Name,ast.Attribute)):
                name = node.id if isinstance(node,ast.Name) else node.attr
                assert not name.startswith(('place_','subscribe_orders','subscribe_positions'))
                assert name not in {'Trading','trading_ws','private_key'}
        assert not any(name.startswith(("signalr", "requests", "httpx", "socket")) for name in modules), path
        assert not any(name.startswith('ssi') for name in modules) or path.name=='ssi.py'


def test_mock_config_does_not_load_dotenv(monkeypatch):
    from hct import config
    def forbidden(*args, **kwargs):
        raise AssertionError("Offline configuration must not load secrets")
    monkeypatch.setattr(config, "load_env", forbidden)
    assert config.load_config()["market"] == "HOSE"


def test_git_does_not_track_secret_files_or_databases():
    import subprocess
    if not (ROOT / '.git').exists():
        import pytest
        pytest.skip('Gói nộp không kèm lịch sử Git; kiểm tra mã và audit vẫn chạy.')
    result=subprocess.run(['git','-c',f'safe.directory={ROOT.as_posix()}',
                           'ls-files','-z'],cwd=ROOT,capture_output=True,check=True)
    paths=result.stdout.decode('utf-8').split('\0')
    assert not [path for path in paths if path and
                (Path(path).name=='.env' or path.startswith('data/') or path.endswith('.db'))]
