"""Regression tests for the Vercel /api proxy deployment.

Chrome Safe Browsing flags the Render hostname, so production traffic must
stay on the Vercel domain: same-origin API base, /api rewrite to Render,
first-party Lax cookies, and OAuth callbacks on the Vercel domain.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FRONTEND = ROOT / "frontend"


def test_vercel_rewrites_api_to_render():
    config = json.loads((FRONTEND / "vercel.json").read_text())
    assert config["rewrites"] == [
        {
            "source": "/api/:path*",
            "destination": "https://new-revexa.onrender.com/api/:path*",
        }
    ]


def test_production_api_base_is_same_origin():
    api_config = (FRONTEND / "api-config.js").read_text()
    assert 'const configuredProductionUrl = "";' in api_config
    assert "onrender.com" not in api_config
    # Empty string must survive in consumers: `||` would fall back to localhost.
    for name in ("app.js", "auth.js", "index.html"):
        source = (FRONTEND / name).read_text()
        assert 'typeof window.REVEXA_API_BASE_URL ===' in source, name
        assert "REVEXA_API_BASE_URL ||" not in source, name


def test_no_frontend_file_navigates_to_render():
    for path in FRONTEND.iterdir():
        if path.suffix in {".js", ".html"}:
            assert "onrender.com" not in path.read_text(), path.name


def test_session_cookie_defaults_to_lax_for_proxy():
    auth = (ROOT / "backend" / "app" / "auth.py").read_text()
    assert 'os.getenv("COOKIE_SAMESITE", "lax")' in auth


def test_deployment_callbacks_use_vercel_domain():
    deployment = (ROOT / "DEPLOYMENT.md").read_text()
    render = (ROOT / "render.yaml").read_text()
    for provider in ("github", "google"):
        callback = f"https://new-revexa.vercel.app/api/auth/{provider}/callback"
        assert callback in deployment
        assert callback in render
    assert not re.search(r"onrender\.com/api/auth/\w+/callback", deployment)
    assert "FRONTEND_URL=https://new-revexa.vercel.app" in deployment
