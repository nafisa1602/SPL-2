"""Shared test setup: a fresh, empty database for every test."""

import os

# Must run before the app is imported, so tests never touch your real database.
os.environ["DATABASE_URL"] = os.environ.get("TEST_DATABASE_URL", "sqlite:///./test.db")
os.environ["SECRET_KEY"] = "only-for-tests-only-for-tests-only-for-tests"

import pytest
from fastapi.testclient import TestClient

from app.database import Base, SessionLocal, engine
from app.main import app
from app.setup_db import add_admin, add_roles

PASSWORD = "test-password-1"


@pytest.fixture
def web():
    """A pretend browser, with one administrator in the database."""
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        add_roles(db)
        add_admin(db, "Admin", "admin@example.com", PASSWORD)
    yield TestClient(app)
    Base.metadata.drop_all(engine)


@pytest.fixture
def login(web):
    """login("a@b.com") gives the header that proves who you are."""

    def do_login(email: str = "admin@example.com") -> dict:
        reply = web.post("/auth/login", data={"username": email, "password": PASSWORD})
        assert reply.status_code == 200
        return {"Authorization": f"Bearer {reply.json()['access_token']}"}

    return do_login


@pytest.fixture
def add_user(web, login):
    """add_user("accountant") creates a user with that role and logs in."""

    def do_add(role: str) -> dict:
        email = f"{role}@example.com"
        new = {"name": role, "email": email, "password": PASSWORD, "role": role}
        assert web.post("/users", json=new, headers=login()).status_code == 201
        return login(email)

    return do_add
