"""Seed synthetic data: one test user and a handful of tasks. Idempotent.

Usage: uv run python scripts/seed.py
The password comes from SEED_PASSWORD (local/CI only; never a real credential).
"""

import os
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import delete, select  # noqa: E402

from app import create_app  # noqa: E402
from app.extensions import db  # noqa: E402
from app.models import Priority, Task, User  # noqa: E402

SEED_EMAIL = "demo@example.com"

SAMPLE_TASKS = [
    ("Write project README", Priority.HIGH, 1, False),
    ("Review open pull requests", Priority.MEDIUM, 2, False),
    ("Update dependency lockfile", Priority.LOW, 7, False),
    ("Plan sprint demo", Priority.HIGH, 3, False),
    ("Fix flaky login test", Priority.MEDIUM, None, False),
    ("Archive old feature branches", Priority.LOW, None, True),
    ("Draft accessibility checklist", Priority.MEDIUM, 10, False),
    ("Set up local Postgres", Priority.LOW, None, True),
    ("Book team retro", Priority.LOW, 5, False),
    ("Rotate dev API keys", Priority.HIGH, None, True),
]


def seed(config_name: str | None = None) -> User:
    password = os.environ.get("SEED_PASSWORD", "").strip()
    if not password:
        raise SystemExit("SEED_PASSWORD must be set (see .env.example)")

    user = db.session.scalar(select(User).where(User.email == SEED_EMAIL))
    if user is None:
        user = User(email=SEED_EMAIL)
        db.session.add(user)
    user.set_password(password)
    db.session.flush()

    db.session.execute(delete(Task).where(Task.owner_id == user.id))
    today = date.today()
    for title, priority, due_in, done in SAMPLE_TASKS:
        db.session.add(
            Task(
                owner_id=user.id,
                title=title,
                priority=priority,
                due_date=today + timedelta(days=due_in) if due_in is not None else None,
                done=done,
            )
        )
    db.session.commit()
    return user


def main() -> None:
    app = create_app()
    with app.app_context():
        user = seed()
        print(f"Seeded {user.email} with {len(SAMPLE_TASKS)} tasks.")


if __name__ == "__main__":
    main()
