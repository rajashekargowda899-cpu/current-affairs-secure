import pytest

import core
import extras
import security


@pytest.fixture
def client(tmp_path, monkeypatch):
    """Each test uses a fresh database and no external LLM or embedding API."""
    monkeypatch.setattr(core, "DB", str(tmp_path / "test.db"))
    for name in ("LLM_URL", "LLM_KEY", "LLM_MODEL", "EMBED_MODEL", "APP_PASSWORD"):
        monkeypatch.delenv(name, raising=False)
    security.hits.clear()
    from app import app

    core.init()
    extras.init()
    monkeypatch.setitem(app.config, "TESTING", True)
    yield app.test_client()
    security.hits.clear()
