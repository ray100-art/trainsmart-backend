"""Tests for reset-token hashing, CSV export safety and API security headers."""
from unittest.mock import patch

from tests.conftest import TestingSession
from app.models.user import User
from app.services import auth_service
from app.services.stats_service import _csv_safe, _blank_if_none


def _capture_reset_token(client, identifier: str) -> str:
    captured = {}

    def fake_send(**kwargs):
        captured["url"] = kwargs["reset_url"]

    with patch("app.services.email_service.send_password_reset_email", side_effect=fake_send):
        res = client.post("/api/v1/auth/forgot-password", json={"identifier": identifier})
    assert res.status_code == 200
    return captured["url"].split("token=", 1)[1]


def test_reset_token_is_stored_hashed_and_still_works(client):
    raw = _capture_reset_token(client, "trainer1")

    db = TestingSession()
    user = db.query(User).filter(User.username == "trainer1").first()
    assert user.setup_token != raw
    assert user.setup_token == auth_service._hash_token(raw)
    db.close()

    res = client.post("/api/v1/auth/setup-password",
                      json={"token": raw, "new_password": "NewPass123!"})
    assert res.status_code == 200, res.json()

    # Link is single-use
    res = client.post("/api/v1/auth/setup-password",
                      json={"token": raw, "new_password": "Another123!"})
    assert res.status_code == 400

    res = client.post("/api/v1/auth/login",
                      json={"username": "trainer1", "password": "NewPass123!"})
    assert res.status_code == 200


def test_stored_hash_cannot_be_used_as_link(client):
    raw = _capture_reset_token(client, "trainer1")
    hashed = auth_service._hash_token(raw)
    res = client.post("/api/v1/auth/setup-password",
                      json={"token": hashed, "new_password": "NewPass123!"})
    assert res.status_code == 400


def test_empty_setup_token_rejected(client):
    res = client.post("/api/v1/auth/setup-password",
                      json={"token": "", "new_password": "NewPass123!"})
    assert res.status_code == 400


def test_csv_formula_cells_are_neutralised():
    assert _csv_safe("=HYPERLINK(\"http://x\")") == "'=HYPERLINK(\"http://x\")"
    assert _csv_safe("+254700") == "'+254700"
    assert _csv_safe("@SUM(A1)") == "'@SUM(A1)"
    assert _csv_safe("Jane Doe") == "Jane Doe"
    assert _csv_safe(-5) == -5


def test_zero_score_exported_as_zero():
    assert _blank_if_none(0) == 0
    assert _blank_if_none(None) == ""


def test_security_headers_present(client):
    res = client.get("/")
    assert res.headers["X-Content-Type-Options"] == "nosniff"
    assert res.headers["X-Frame-Options"] == "DENY"
