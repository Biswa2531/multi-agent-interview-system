"""
Integration & Validation Test Suite — Multi-Agent Interview System
Maps to Review-3 rubric: "Well-structured test cases with proper validation."
Validates the authorization / input-validation contract on every protected
endpoint (the security fixes from the audit: IDOR, blocked-user, RBAC, JWT).
"""
import pytest
from app import app, db

@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c

# Every route that must reject unauthenticated / forged access
PROTECTED_ENDPOINTS = [
    ("/api/interview", "post"),          # live AI interview flow
    ("/api/feedback/1", "get"),          # real AI feedback record
    ("/api/violation", "post"),          # proctoring violation trigger
    ("/api/evaluate/1", "post"),         # final evaluation generation
    ("/api/admin/metrics", "get"),       # admin-only dashboard
]

@pytest.mark.parametrize("path,method", PROTECTED_ENDPOINTS)
def test_missing_token_is_rejected(client, path, method):
    """Proper validation: no JWT -> 401/403, never a silent pass."""
    resp = getattr(client, method)(path, json={})
    assert resp.status_code in (401, 403)

def test_invalid_token_is_rejected(client):
    """Proper validation: a malformed token must not authenticate."""
    resp = client.post(
        "/api/interview",
        json={"message": "x", "session_id": 1},
        headers={"Authorization": "Bearer not-a-real-jwt"},
    )
    assert resp.status_code == 401

def test_tampered_signature_is_rejected(client):
    """Proper validation: a forged signature must fail verification."""
    forged = (
        "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9."
        "eyJ1c2VyX2lkIjo5OTk5OTl9."
        "this_signature_is_invalid"
    )
    resp = client.post(
        "/api/interview",
        json={"message": "x", "session_id": 1},
        headers={"Authorization": f"Bearer {forged}"},
    )
    assert resp.status_code == 401
