"""Security headers on every response type, and cookie flags."""

import pytest

from tests.conftest import TEST_PASSWORD

REQUIRED_CSP_DIRECTIVES = {
    "default-src": "'self'",
    "script-src": "'self'",
    "object-src": "'none'",
    "base-uri": "'self'",
    "frame-ancestors": "'none'",
}


def _csp(headers) -> dict[str, str]:
    parts = [p.strip() for p in headers["Content-Security-Policy"].split(";") if p.strip()]
    return {p.split()[0]: " ".join(p.split()[1:]) for p in parts}


@pytest.mark.parametrize("path", ["/", "/auth/login", "/tasks", "/api/tasks", "/healthz", "/nope"])
def test_security_headers_on_all_responses(client, path):
    headers = client.get(path).headers
    csp = _csp(headers)
    for directive, value in REQUIRED_CSP_DIRECTIVES.items():
        assert csp.get(directive) == value, f"{path}: CSP {directive}={csp.get(directive)!r}"
    assert "'unsafe-inline'" not in headers["Content-Security-Policy"]
    assert "'unsafe-eval'" not in headers["Content-Security-Policy"]
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert headers["X-Frame-Options"] == "DENY"
    assert headers.get("Referrer-Policy")


def test_session_cookie_flags_after_login(client):
    resp = client.post(
        "/auth/login", data={"email": "tester@example.com", "password": TEST_PASSWORD}
    )
    cookies = [c for c in resp.headers.getlist("Set-Cookie") if c.startswith("session=")]
    assert cookies, "login must set the session cookie"
    flags = cookies[-1].lower()
    assert "secure" in flags
    assert "httponly" in flags
    assert "samesite=lax" in flags or "samesite=strict" in flags


def test_remember_cookie_flags(client):
    resp = client.post(
        "/auth/login",
        data={"email": "tester@example.com", "password": TEST_PASSWORD, "remember": "y"},
    )
    remember = [c for c in resp.headers.getlist("Set-Cookie") if c.startswith("remember_token=")]
    assert remember
    flags = remember[-1].lower()
    assert "secure" in flags
    assert "httponly" in flags


def test_untrusted_host_is_rejected(client):
    assert client.get("/", headers={"Host": "evil.example"}).status_code == 400
