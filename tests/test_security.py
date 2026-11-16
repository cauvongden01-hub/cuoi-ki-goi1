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


def test_offline_runtime_has_no_market_sdk_or_connection_code():
    requirements = (ROOT / "requirements.txt").read_text(encoding="utf-8").lower()
    assert "ssi-" not in requirements and "signalr" not in requirements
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
        assert not any(name.startswith(("ssi", "signalr", "requests", "httpx", "socket")) for name in modules), path


def test_mock_config_does_not_load_dotenv(monkeypatch):
    from hct import config
    def forbidden(*args, **kwargs):
        raise AssertionError("Offline configuration must not load secrets")
    monkeypatch.setattr(config, "load_env", forbidden)
    assert config.load_config()["market"] == "HOSE"
