from contextlib import contextmanager
from datetime import datetime, timezone
import base64

from fastapi.testclient import TestClient
import pytest
from app import main
from app.scoring import QUESTIONS, QUIZ_VERSION, MODEL_VERSION

class FakeConnection:
    def __init__(self): self.calls=[]
    def execute(self, query, params=()): self.calls.append((query, params)); return self
    def fetchone(self): return {"ok": 1}
    def fetchall(self): return []

@pytest.fixture
def client(monkeypatch):
    fake=FakeConnection()
    @contextmanager
    def fake_connection(): yield fake
    monkeypatch.setattr(main,"connection",fake_connection)
    return TestClient(main.app),fake

def valid_payload():
    return {"quiz_version":QUIZ_VERSION,"model_version":MODEL_VERSION,"research_consent":True,
      "consent_policy_version":"2026-11","consent_at":datetime.now(timezone.utc).isoformat(),
      "answers":{str(i):[0] for i in range(20)}}

def test_config_and_health(client):
    c,_=client
    cfg=c.get("/api/quiz/config").json()
    assert len(cfg["questions"]) == 20
    assert c.get("/api/health").status_code == 200

def test_quiz_submission_recalculates_and_stores_answer_rows(client):
    c,db=client
    response=c.post("/api/quiz/submit",json=valid_payload())
    assert response.status_code == 200
    assert response.json()["ranked"]
    assert len(db.calls) == 21

def test_consent_version_and_answer_validation(client):
    c,_=client
    payload=valid_payload(); payload["research_consent"]=False
    assert c.post("/api/quiz/submit",json=payload).status_code == 422
    payload=valid_payload(); payload["consent_policy_version"]="old"
    assert c.post("/api/quiz/submit",json=payload).status_code == 422
    payload=valid_payload(); payload["answers"]["0"]=[99]
    assert c.post("/api/quiz/submit",json=payload).status_code == 422

def test_feedback_unlinked_and_event_allowlist(client):
    c,db=client
    feedback={"research_consent":False,"quiz_rating":5,"liked_feedback":"It was fun"}
    assert c.post("/api/feedback",json=feedback).status_code == 201
    assert c.post("/api/feedback",json={"research_consent":False,"submission_id":"00000000-0000-0000-0000-000000000001","quiz_rating":4}).status_code == 422
    event={"event_name":"page_view","analytics_consent":True,"analytics_consent_version":"2026-11","analytics_consent_at":datetime.now(timezone.utc).isoformat(),"page_path":"/","source":"Direct"}
    assert c.post("/api/events",json=event).status_code == 202
    event["event_name"]="unknown"
    assert c.post("/api/events",json=event).status_code == 422
    assert len(db.calls) == 2

def test_admin_routes_require_auth(client):
    c,_=client
    assert c.get("/api/admin/overview").status_code == 401
    assert c.get("/api/admin/export/submissions").status_code == 401

def test_admin_login_issues_http_only_session(client, monkeypatch):
    c,_=client
    import bcrypt
    from app.config import get_settings
    cfg=get_settings(); monkeypatch.setattr(cfg,"admin_username","team"); monkeypatch.setattr(cfg,"admin_password_hash",bcrypt.hashpw(b"a-long-test-password",bcrypt.gensalt()).decode()); monkeypatch.setattr(cfg,"session_secret","x"*48)
    auth=base64.b64encode(b"team:a-long-test-password").decode()
    response=c.post("/api/admin/login",headers={"Authorization":f"Basic {auth}"})
    assert response.status_code == 200
    cookie=response.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie
    assert c.post("/api/admin/logout").status_code == 200

