from app.auth import _pkce_pair, _login_blocked, _record_login_failure, _login_failures
import hashlib, base64
def test_pkce():
    v,c=_pkce_pair()
    assert base64.urlsafe_b64encode(hashlib.sha256(v.encode()).digest()).decode().rstrip("=")==c
def test_login_lockout():
    _login_failures.clear()
    for _ in range(5): _record_login_failure("a@b.com")
    assert _login_blocked("a@b.com")
    _login_failures.clear()
