"""Shared test fixtures. Every database is a SQLite file under the test's own directory."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from tests.support.schema import METADATA
from xtr_orm.migrations import MigrationsConfig, Migrator

if TYPE_CHECKING:
    from collections.abc import AsyncIterator


def pytest_configure(config: pytest.Config) -> None:
    # tmp_path directories stay in the package's own .tmp/, never in the system temp
    # directory, wherever pytest is started from. An explicit --basetemp still wins.
    chosen: object = config.getoption("basetemp")
    if chosen is None:
        scratch = Path(__file__).resolve().parents[1] / ".tmp"
        scratch.mkdir(exist_ok=True)
        config.option.basetemp = str(scratch / "pytest")


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
def database_url(tmp_path: Path) -> str:
    return f"sqlite+aiosqlite:///{tmp_path / 'app.sqlite'}"


@pytest.fixture
def migrations_directory(tmp_path: Path) -> Path:
    return tmp_path / "migrations"


@pytest.fixture
async def engine(database_url: str) -> AsyncIterator[AsyncEngine]:
    built = create_async_engine(database_url)
    yield built
    await built.dispose()


@pytest.fixture
def migrator(engine: AsyncEngine, migrations_directory: Path) -> Migrator:
    config = MigrationsConfig(directory=str(migrations_directory), render_as_batch=True)
    return Migrator(engine, config, METADATA)
