"""Every non-public route must reject anonymous users (302 to login, or 401 for the API)."""

from tests.security.conftest import PUBLIC_ENDPOINTS, build_path, protected_rules


def test_inventory_is_not_empty(app):
    # Guards against the inventory silently matching nothing.
    assert len(protected_rules(app)) >= 4


def test_public_allowlist_only_names_real_endpoints(app):
    endpoints = {r.endpoint for r in app.url_map.iter_rules()}
    assert endpoints >= PUBLIC_ENDPOINTS


def test_every_protected_route_rejects_anonymous(app):
    app.config["WTF_CSRF_ENABLED"] = False  # isolate the auth check from CSRF
    client = app.test_client()
    failures = []
    for rule in protected_rules(app):
        path = build_path(rule)
        for method in sorted((rule.methods or set()) - {"HEAD", "OPTIONS"}):
            resp = client.open(path, method=method)
            ok = resp.status_code == 401 or (
                resp.status_code == 302 and "/auth/login" in resp.headers.get("Location", "")
            )
            if not ok:
                failures.append(f"{method} {path} ({rule.endpoint}) -> {resp.status_code}")
    assert not failures, "Routes reachable without login:\n" + "\n".join(failures)


def test_api_rejects_anonymous_with_json_401(app):
    resp = app.test_client().get("/api/tasks")
    assert resp.status_code == 401
    assert resp.is_json
