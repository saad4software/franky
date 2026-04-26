"""Test setup: set DB_NAME before any app imports so the engine uses an isolated SQLite file."""

from __future__ import annotations

import os
import uuid

# Relative path: `sqlite+aiosqlite:///./{name}` in config breaks for absolute paths.
_test_db_file = f".pytest_franky_{uuid.uuid4().hex}.sqlite"
os.environ["DB_NAME"] = _test_db_file

import pytest
from httpx import ASGITransport, AsyncClient
from sqlmodel import SQLModel

from main import app
from src.core.dependencies import engine


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    try:
        os.unlink(_test_db_file)
    except OSError:
        pass


@pytest.fixture(autouse=True)
async def reset_database() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.drop_all)
        await conn.run_sync(SQLModel.metadata.create_all)
    yield


@pytest.fixture
async def client() -> AsyncClient:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
