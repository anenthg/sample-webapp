"""State-changing requests without a CSRF token must fail."""

from tests.conftest import TEST_PASSWORD
from tests.security.conftest import build_path, csrf_token_from


def _login_with_token(client):
    token = csrf_token_from(client.get("/auth/login").data)
    resp = client.post(
        "/auth/login",
        data={"email": "tester@example.com", "password": TEST_PASSWORD, "csrf_token": token},
    )
    assert resp.status_code == 302


def test_login_post_without_token_fails(csrf_app):
    resp = csrf_app.test_client().post(
        "/auth/login", data={"email": "tester@example.com", "password": TEST_PASSWORD}
    )
    assert resp.status_code == 400


def test_every_post_route_requires_csrf_when_logged_in(csrf_app):
    client = csrf_app.test_client()
    _login_with_token(client)
    failures = []
    for rule in csrf_app.url_map.iter_rules():
        if "POST" not in (rule.methods or set()) or rule.endpoint == "auth.login":
            continue
        path = build_path(rule)
        resp = client.post(path, data={})
        if resp.status_code != 400:
            failures.append(f"POST {path} ({rule.endpoint}) -> {resp.status_code}")
    assert not failures, "POST routes accepted a request without a CSRF token:\n" + "\n".join(
        failures
    )


def test_api_post_with_header_token_succeeds(csrf_app):
    client = csrf_app.test_client()
    _login_with_token(client)
    token = csrf_token_from(client.get("/tasks").data)
    # The task does not exist, so 404 proves the request got past CSRF.
    resp = client.post("/api/tasks/999999/toggle", headers={"X-CSRFToken": token})
    assert resp.status_code == 404
