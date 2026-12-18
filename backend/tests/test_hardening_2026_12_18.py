"""Regression tests for the 2026-12-18 UI/bugfix pass. Offline only."""
import pytest

from app.ai.repository_agent import execute_tool
from app.github.client import (
    _validate_repo_path,
    parse_pr_url,
    parse_repo_url,
)
from app.models import PRRequest, RepositoryChatRequest
from app.repository.discovery import should_ignore_file


def test_parse_repo_url_accepts_normal_github_url():
    assert parse_repo_url("https://github.com/Gurkirat19/Revexa") == {
        "owner": "Gurkirat19", "repo": "Revexa",
    }
    assert parse_repo_url("https://github.com/Gurkirat19/Revexa.git")["repo"] == "Revexa"


@pytest.mark.parametrize("url", [
    "https://github.com/../user",
    "https://github.com/owner/..",
    "https://github.com/owner/%2e%2e",
    "javascript://github.com/owner/repo",
    "https://user:pass@github.com/owner/repo",
    "https://github.com:8443/owner/repo",
    "https://evil.example/owner/repo",
])
def test_parse_repo_url_rejects_traversal_and_spoofing(url):
    with pytest.raises(ValueError):
        parse_repo_url(url)


def test_parse_pr_url_rejects_traversal_and_zero():
    assert parse_pr_url("https://github.com/owner/repo/pull/12")["pr_number"] == 12
    with pytest.raises(ValueError):
        parse_pr_url("https://github.com/../repo/pull/1")
    with pytest.raises(ValueError):
        parse_pr_url("https://github.com/owner/repo/pull/0")


@pytest.mark.parametrize("path", ["../secret", "a/../../b", "/etc/passwd",
                                  "a//b", "./x.py", "a\\..\\b", ""])
def test_validate_repo_path_rejects_traversal(path):
    with pytest.raises(ValueError):
        _validate_repo_path(path)


def test_validate_repo_path_quotes_segments():
    assert _validate_repo_path("src/my file.py") == "src/my%20file.py"


def test_agent_tool_cannot_read_undiscovered_files():
    discovered = [{"path": "app/main.py", "size": 10}]
    for path in [".env", "../other-repo/secret.py", "config/credentials.json"]:
        result = execute_tool(
            "read_repository_file", {"path": path}, discovered, "owner", "repo",
        )
        assert "error" in result


def test_discovery_ignores_nested_vendor_dirs_and_secrets():
    assert should_ignore_file("frontend/node_modules/pkg/index.js")
    assert should_ignore_file("a/b/__pycache__/x.py")
    assert should_ignore_file("config/credentials.json")
    assert should_ignore_file("keys/id_rsa")
    assert should_ignore_file(".env.production")
    assert not should_ignore_file("src/app.py")


def test_model_field_is_constrained():
    assert PRRequest(pr_url="https://github.com/o/r/pull/1", model="compare")
    with pytest.raises(Exception):
        PRRequest(pr_url="https://github.com/o/r/pull/1", model="anything-else")
    with pytest.raises(Exception):
        RepositoryChatRequest(
            repo_url="https://github.com/o/r", question="hi", model="compare",
        )
