"""Shared fixtures. Tests that touch the database use a separate `climate_test`
database so development data is never modified."""

import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

import app.models  # noqa: F401
from app.db.base import Base
from app.core.rate_limit import limiter
from app.services import cache as upstream_cache
from app.db.session import get_db
from app.main import app

TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL", "postgresql+psycopg://climate:climate_dev@localhost:5433/climate_test"
)


@pytest.fixture(scope="session")
def test_engine():
    engine = create_engine(TEST_DATABASE_URL)
    try:
        with engine.begin() as conn:
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        # Rebuild from the models every session so the test schema cannot drift
        # (create_all alone never alters tables that already exist).
        Base.metadata.drop_all(engine)
        Base.metadata.create_all(engine)
    except Exception:
        pytest.skip("test database not available")
    yield engine
    engine.dispose()


@pytest.fixture
def db_client(test_engine):
    """A TestClient wired to the test database, with tables emptied per test."""
    Session = sessionmaker(bind=test_engine, autoflush=False, expire_on_commit=False)

    def override_get_db():
        db = Session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()
    with test_engine.begin() as conn:
        conn.execute(text("TRUNCATE users RESTART IDENTITY CASCADE"))


@pytest.fixture(autouse=True)
def _fresh_rate_limits():
    limiter.reset()
    upstream_cache.clear()
    yield
