"""Regression tests: sessions/activity/analysis not working (2026-12-18).

Root causes covered:
1. Repository analysis never recorded local history, so Sessions, Activity
   and Analytics stayed empty (only PR reviews recorded).
2. Analysis/review hard-required a connected GitHub account, so email/Google
   users (or anyone before OAuth setup) got 403 even for public repos.
3. Sessions empty-state button was bound once at load, then innerHTML
   re-render killed it.
"""
import os
import tempfile
from pathlib import Path

os.environ.setdefault("AUTH_DB_PATH", tempfile.mktemp(suffix=".db"))
from cryptography.fernet import Fernet

os.environ.setdefault("TOKEN_ENCRYPTION_KEY", Fernet.generate_key().decode())
os.environ.setdefault("GEMINI_API_KEY", "test-key")
os.environ.setdefault("GROQ_API_KEY", "test-key")

from fastapi.testclient import TestClient

import app.auth as auth_module
import app.main as main_module
from app.auth import get_optional_github_token, require_authenticated_user
from app.github.client import github_headers, reset_request_github_token, set_request_github_token
from app.main import app

FRONTEND = Path(__file__).resolve().parents[2] / "frontend"
client = TestClient(app)


class _Ok:
    status_code = 200
    ok = True


def test_optional_token_empty_for_email_user():
    assert get_optional_github_token({"id": 1, "github_id": -5}) == ""
    assert get_optional_github_token({"id": 1, "github_id": None}) == ""


def test_public_headers_have_no_authorization():
    marker = set_request_github_token("")
    try:
        assert "Authorization" not in github_headers()
    finally:
        reset_request_github_token(marker)


def test_email_user_can_analyze_public_repo(monkeypatch):
    monkeypatch.setattr(auth_module.requests, "get", lambda *a, **k: _Ok())
    monkeypatch.setattr(
        main_module, "repository_agent",
        lambda **kwargs: {"answer": "Auth uses sessions.", "question": kwargs["question"]},
    )
    app.dependency_overrides[require_authenticated_user] = lambda: {
        "id": 7, "github_id": -1, "provider": "email",
    }
    try:
        response = client.post(
            "/api/repository/chat",
            json={"repo_url": "https://github.com/owner/public-repo",
                  "question": "How does auth work?", "model": "gemini"},
            headers={"Origin": "http://127.0.0.1:5500"},
        )
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 200, response.text
    assert response.json()["answer"] == "Auth uses sessions."


def test_email_user_can_review_public_pr(monkeypatch):
    monkeypatch.setattr(auth_module.requests, "get", lambda *a, **k: _Ok())
    monkeypatch.setattr(main_module, "get_pr", lambda *a: {
        "title": "Fix login", "body": "", "user": {"login": "dev"},
        "state": "open", "created_at": "2026-12-18", "updated_at": "2026-12-18",
        "additions": 3, "deletions": 1, "changed_files": 1,
    })
    monkeypatch.setattr(main_module, "get_pr_files", lambda *a: [])
    monkeypatch.setattr(main_module, "review_code",
                        lambda *a: {"issues": [], "summary": "Clean"})
    app.dependency_overrides[require_authenticated_user] = lambda: {
        "id": 7, "github_id": -1, "provider": "email",
    }
    try:
        response = client.post(
            "/api/review",
            json={"pr_url": "https://github.com/owner/public-repo/pull/1",
                  "model": "gemini"},
            headers={"Origin": "http://localhost:3000"},
        )
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 200, response.text
    assert response.json()["verdict"]["label"]


def test_dev_cors_origin_allowed():
    response = client.post(
        "/api/auth/logout", headers={"Origin": "http://localhost:5173"})
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_analysis_records_workspace_session():
    js = (FRONTEND / "app.js").read_text()
    assert js.count("recordWorkspaceSession({") >= 2
    assert 'type: "Repository analysis"' in js
    assert 'type: "PR review"' in js


def test_go_page_buttons_use_delegation():
    js = (FRONTEND / "app.js").read_text()
    assert 'closest("[data-go-page]")' in js
    assert 'querySelectorAll("[data-go-page]")' not in js


def test_missing_provider_key_clear_error(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    app.dependency_overrides[require_authenticated_user] = lambda: {
        "id": 7, "github_id": -1, "provider": "email",
    }
    try:
        response = client.post(
            "/api/repository/chat",
            json={"repo_url": "https://github.com/owner/public-repo",
                  "question": "How?", "model": "gemini"},
            headers={"Origin": "http://127.0.0.1:5500"},
        )
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 503
    assert "backend/.env" in response.json()["detail"]
