import os

import pytest
from dotenv import load_dotenv

load_dotenv()
os.environ.setdefault("SEED_PASSWORD", "test-only-password")

from app import create_app  # noqa: E402
from app.extensions import db  # noqa: E402
from app.models import User  # noqa: E402

TEST_PASSWORD = "test-only-password"


@pytest.fixture
def app():
    app = create_app("testing")
    with app.app_context():
        db.drop_all()
        db.create_all()
        user = User(email="tester@example.com")
        user.set_password(TEST_PASSWORD)
        db.session.add(user)
        db.session.commit()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def csrf_off_app(app):
    app.config["WTF_CSRF_ENABLED"] = False
    return app


@pytest.fixture
def client(csrf_off_app):
    return csrf_off_app.test_client()


@pytest.fixture
def logged_in(client):
    resp = client.post(
        "/auth/login", data={"email": "tester@example.com", "password": TEST_PASSWORD}
    )
    assert resp.status_code == 302
    return client
