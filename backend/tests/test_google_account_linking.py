"""Google sign-in links to an existing account with the same verified email.

Previously this returned auth_error=account_exists and blocked sign-in.
Linking safeguards: password invalidated, old sessions revoked, conflicts
(different google_sub / signed into another account / duplicate emails)
still refused.
"""
import os
import tempfile
import time

os.environ.setdefault("AUTH_DB_PATH", tempfile.mktemp(suffix=".db"))
from cryptography.fernet import Fernet

os.environ.setdefault("TOKEN_ENCRYPTION_KEY", Fernet.generate_key().decode())

import pytest
from fastapi.testclient import TestClient

import app.auth as auth_module
from app.main import app

client = TestClient(app, follow_redirects=False)


class _TokenResponse:
    ok = True

    def json(self):
        return {"id_token": "fake-id-token"}


@pytest.fixture()
def google_env(monkeypatch, tmp_path):
    monkeypatch.setattr(auth_module, "DB_PATH", tmp_path / "auth.db")
    monkeypatch.setattr(auth_module, "GOOGLE_CLIENT_ID", "test-client-id")
    monkeypatch.setattr(auth_module, "GOOGLE_CLIENT_SECRET", "test-secret")
    monkeypatch.setattr(auth_module.requests, "post", lambda *a, **k: _TokenResponse())
    auth_module.init_auth_db()
    claims = {
        "sub": "google-sub-1",
        "email": "person@example.com",
        "email_verified": True,
        "name": "Person",
        "picture": "https://example.com/p.png",
        "nonce": "nonce-1",
    }
    import google.oauth2.id_token as google_id_token

    monkeypatch.setattr(
        google_id_token, "verify_oauth2_token", lambda *a, **k: dict(claims))
    return claims


def _insert_user(email="person@example.com", provider="email", github_id=-11,
                 password_hash="pbkdf2_sha256$310000$c2FsdA==$aGFzaA==",
                 google_sub=None):
    now = int(time.time())
    with auth_module._db() as db:
        cursor = db.execute(
            """INSERT INTO users(github_id,login,name,email,avatar_url,github_token,
               created_at,updated_at,provider,password_hash,google_sub)
               VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
            (github_id, email, "Existing", email, None,
             auth_module._fernet().encrypt(b"").decode(), now, now,
             provider, password_hash, google_sub))
        return cursor.lastrowid


def _callback(cookies=None):
    jar = {"ci_google_state": "state-1", "ci_google_verifier": "v",
           "ci_google_nonce": "nonce-1"}
    jar.update(cookies or {})
    return client.get("/api/auth/google/callback",
                      params={"code": "code-1", "state": "state-1"}, cookies=jar)


def test_google_links_existing_email_account(google_env):
    user_id = _insert_user()
    # Pre-existing session that must be revoked on linking.
    with auth_module._db() as db:
        db.execute("INSERT INTO sessions VALUES(?,?,?,?)",
                   (auth_module._hash_session("old-session"), user_id,
                    int(time.time()) + 3600, int(time.time())))
    response = _callback()
    assert response.status_code == 303, response.text
    assert "auth=connected" in response.headers["location"]
    assert "linked=google" in response.headers["location"]
    assert "ci_session=" in response.headers.get("set-cookie", "")
    with auth_module._db() as db:
        row = db.execute("SELECT google_sub,password_hash FROM users WHERE id=?",
                         (user_id,)).fetchone()
        sessions = db.execute("SELECT session_hash FROM sessions WHERE user_id=?",
                              (user_id,)).fetchall()
    assert row["google_sub"] == "google-sub-1"
    assert row["password_hash"] is None  # unverified password invalidated
    assert auth_module._hash_session("old-session") not in [s[0] for s in sessions]
    assert len(sessions) == 1  # only the new Google session


def test_google_new_user_still_created(google_env):
    response = _callback()
    assert response.status_code == 303
    assert "linked=google" not in response.headers["location"]
    with auth_module._db() as db:
        row = db.execute("SELECT provider,google_sub FROM users").fetchone()
    assert row["provider"] == "google" and row["google_sub"] == "google-sub-1"


def test_google_conflict_different_sub_refused(google_env):
    _insert_user(google_sub="someone-elses-sub")
    response = _callback()
    assert "auth_error=account_exists" in response.headers["location"]


def test_google_unverified_email_refused(google_env, monkeypatch):
    _insert_user()
    google_env["email_verified"] = False
    import google.oauth2.id_token as google_id_token

    monkeypatch.setattr(google_id_token, "verify_oauth2_token",
                        lambda *a, **k: dict(google_env))
    response = _callback()
    assert "auth_error=google_email_unverified" in response.headers["location"]
    with auth_module._db() as db:
        row = db.execute("SELECT google_sub FROM users").fetchone()
    assert row["google_sub"] is None
