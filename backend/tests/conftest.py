import os

import pytest
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from alembic import command
from app import models  # noqa: F401
from app.core.config import Settings, get_settings
from app.core.rate_limit import auth_rate_limiter
from app.db.session import Base, get_db
from app.main import app


@pytest.fixture(autouse=True)
def reset_rate_limiter():
    auth_rate_limiter.reset()
    yield
    auth_rate_limiter.reset()


@pytest.fixture(scope="session")
def _pg_engine():
    test_db_url = os.environ.get("TEST_DATABASE_URL")
    if not test_db_url:
        return None
    engine = create_engine(test_db_url, pool_pre_ping=True)
    with engine.begin() as conn:
        conn.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public;"))
    os.environ["DATABASE_URL"] = test_db_url
    get_settings.cache_clear()
    alembic_cfg = Config("alembic.ini")
    command.upgrade(alembic_cfg, "head")
    return engine


@pytest.fixture
def db_session(_pg_engine):
    """Utilise PostgreSQL (via TEST_DATABASE_URL) ou SQLite en mémoire par défaut."""
    if _pg_engine is not None:
        table_names = ", ".join(f'"{t.name}"' for t in Base.metadata.sorted_tables)
        with _pg_engine.begin() as conn:
            conn.execute(text(f"TRUNCATE TABLE {table_names} RESTART IDENTITY CASCADE"))
        with sessionmaker(bind=_pg_engine, expire_on_commit=False)() as session:
            yield session
        return

    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    with sessionmaker(bind=engine, expire_on_commit=False)() as session:
        yield session


@pytest.fixture
def client(db_session):
    app.dependency_overrides[get_db] = lambda: db_session
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def registration_closed():
    app.dependency_overrides[get_settings] = lambda: Settings(registration_open=False)
