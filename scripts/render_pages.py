"""Render every GET page (anonymous and logged in, plus form-error states) to build/html/.

html-validate then checks real rendered output, not raw Jinja templates.
Uses the testing config and database; run after migrations.
"""

import os
import secrets
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import create_app
from app.extensions import db
from app.models import User

OUT = Path("build/html")
PASSWORD = secrets.token_urlsafe(16)  # throwaway user in the test DB


def main() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    app = create_app(os.environ.get("RENDER_CONFIG", "testing"))
    app.config["WTF_CSRF_ENABLED"] = False
    pages: dict[str, bytes] = {}
    with app.app_context():
        db.drop_all()
        db.create_all()
        user = User(email="render@example.com")
        user.set_password(PASSWORD)
        db.session.add(user)
        db.session.commit()

        client = app.test_client()
        anon_rules = [
            r
            for r in app.url_map.iter_rules()
            if "GET" in (r.methods or set()) and not r.arguments and r.endpoint != "healthz"
        ]
        for rule in anon_rules:
            resp = client.get(rule.rule)
            if resp.status_code == 200 and resp.mimetype == "text/html":
                pages[f"anon{rule.rule}"] = resp.data
        pages["anon/login-error"] = client.post("/auth/login", data={"email": "not-an-email"}).data

        client.post("/auth/login", data={"email": "render@example.com", "password": PASSWORD})
        for rule in anon_rules:
            resp = client.get(rule.rule)
            if resp.status_code == 200 and resp.mimetype == "text/html":
                pages[f"user{rule.rule}"] = resp.data
        pages["user/task-form-error"] = client.post(
            "/tasks/new", data={"title": "", "priority": "bad", "due_date": "2000-01-01"}
        ).data
        db.session.remove()  # release row/table locks before dropping
        db.drop_all()

    for name, body in pages.items():
        slug = name.strip("/").replace("/", "_") or "index"
        (OUT / f"{slug}.html").write_bytes(body)
    print(f"Rendered {len(pages)} pages to {OUT}/")


if __name__ == "__main__":
    main()
