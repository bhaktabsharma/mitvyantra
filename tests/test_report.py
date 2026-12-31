from fastapi.testclient import TestClient
from app import server
from ml.synthetic import build as demo
from ml.report import build

def test_report_and_evidence(tmp_path, monkeypatch):
    demo(tmp_path)
    assert 1 <= build(tmp_path, tmp_path / "r.pdf") <= 5
    monkeypatch.setattr(server, "DATA", tmp_path)
    body = TestClient(server.app).get("/api/evidence").json()
    assert body["demo"] and body["model"] and body["plan_test"] is None
