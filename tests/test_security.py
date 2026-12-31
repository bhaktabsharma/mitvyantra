from fastapi.testclient import TestClient
from app import server

web = TestClient(server.app)

def test_password_protects_everything_but_health(monkeypatch):
    monkeypatch.setenv("APP_PASSWORD", "s3cret")
    assert web.get("/api/evidence").status_code == 401
    assert web.get("/api/evidence", auth=("judge", "wrong")).status_code == 401
    assert web.get("/api/evidence", auth=("judge", "s3cret")).status_code == 200
    assert web.get("/api/health").status_code == 200

def test_bad_input_is_refused():
    assert web.post("/api/chat", content=b"x" * 30_000).status_code == 413
    assert web.post("/api/chat", json={"message": ""}).status_code == 422
    assert web.post("/api/approve", json={"avoid": [""]}).status_code == 422
    assert web.post("/api/approve", json={}).status_code == 422

def test_rate_limit_per_client():
    codes = [web.post("/api/approve", json={}).status_code for _ in range(31)]
    assert codes[-1] == 429 and codes[:30] == [422] * 30
