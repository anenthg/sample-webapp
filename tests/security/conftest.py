import re

import pytest
from werkzeug.routing import Rule

# Endpoints reachable without logging in. Adding to this list is a Class C
# change (code-owner review): every other route must reject anonymous users.
PUBLIC_ENDPOINTS = frozenset({"static", "healthz", "main.index", "auth.login"})


def build_path(rule: Rule) -> str:
    """Build a concrete URL for a rule, filling variables with dummy values."""
    assert rule.map is not None
    values = {}
    for arg in rule.arguments:
        converter = rule._converters[arg]
        values[arg] = (
            1 if type(converter).__name__ in {"IntegerConverter", "NumberConverter"} else "x"
        )
    adapter = rule.map.bind("127.0.0.1")
    return adapter.build(rule.endpoint, values, method=next(iter(rule.methods or {"GET"})))


def csrf_token_from(html: bytes) -> str:
    match = re.search(rb'<meta name="csrf-token" content="([^"]+)"', html)
    assert match, "page must expose the CSRF token in a meta tag"
    return match.group(1).decode()


@pytest.fixture
def csrf_app(app):
    """The app with CSRF protection ON (the default fixture turns it off)."""
    app.config["WTF_CSRF_ENABLED"] = True
    return app


def protected_rules(app) -> list[Rule]:
    return [r for r in app.url_map.iter_rules() if r.endpoint not in PUBLIC_ENDPOINTS]
