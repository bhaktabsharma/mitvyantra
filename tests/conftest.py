import pytest
from app import server

@pytest.fixture(autouse=True)
def clean_server(monkeypatch):
    for name in ("ANTHROPIC_API_KEY", "APP_PASSWORD", "SAVE_APPROVALS"):
        monkeypatch.delenv(name, raising=False)
    server.hits.clear()
