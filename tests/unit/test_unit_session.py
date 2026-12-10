"""Unit tests for :func:`xtr_orm.own_unit_session`; the database is a SQLite file."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from typing import TYPE_CHECKING, cast

import pytest
from advanced_alchemy.routing import stick_to_primary_var
from sqlalchemy import text
from xtr_dependency_injection import Kernel, ScopeFactoryInterface

from xtr_orm import ConnectionRegistry, own_unit_session

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.anyio


def _kernel(tmp_path: Path) -> Kernel:
    """Return a kernel whose default connection's database holds one probe table."""
    with closing(sqlite3.connect(tmp_path / "app.sqlite")) as database:
        _ = database.execute("create table probe (value integer)")
        database.commit()
    return Kernel(
        "tests.fixtures.app_orm",
        env="test",
        environ={
            "ORM_TEST_URL": f"sqlite+aiosqlite:///{tmp_path / 'app.sqlite'}",
            "ORM_TEST_REPORTS_URL": f"sqlite+aiosqlite:///{tmp_path / 'reports.sqlite'}",
            "ORM_TEST_MIGRATIONS": str(tmp_path / "migrations"),
        },
    )


def _probed(tmp_path: Path) -> int:
    """Return how many rows the probe table holds, read outside every session."""
    with closing(sqlite3.connect(tmp_path / "app.sqlite")) as database:
        return cast("int", database.execute("select count(*) from probe").fetchone()[0])


async def test_what_the_unit_commits_stays_stored_through_a_rollback_of_the_one_under_way(
    tmp_path: Path,
) -> None:
    async with await _kernel(tmp_path).boot() as booted:
        scope_factory = await booted.container.get(ScopeFactoryInterface)
        registry = await booted.container.get(ConnectionRegistry)

        async with scope_factory.unit_of_work():
            async with own_unit_session(scope_factory) as session:
                _ = await session.execute(text("insert into probe values (1)"))
                await session.commit()

            # Pending in the unit under way, which ends without committing it.
            under_way = await registry.session()
            _ = await under_way.execute(text("insert into probe values (7)"))

        assert _probed(tmp_path) == 1


async def test_the_session_handed_over_is_not_the_one_of_the_unit_under_way(
    tmp_path: Path,
) -> None:
    async with await _kernel(tmp_path).boot() as booted:
        scope_factory = await booted.container.get(ScopeFactoryInterface)
        registry = await booted.container.get(ConnectionRegistry)

        async with scope_factory.unit_of_work():
            under_way = await registry.session()
            async with own_unit_session(scope_factory) as session:
                own = session

        assert own is not under_way


async def test_the_session_is_the_one_the_registry_hands_over_within_the_unit(
    tmp_path: Path,
) -> None:
    async with await _kernel(tmp_path).boot() as booted:
        scope_factory = await booted.container.get(ScopeFactoryInterface)
        registry = await booted.container.get(ConnectionRegistry)

        async with own_unit_session(scope_factory) as session:
            assert await registry.session() is session


async def test_a_primary_unit_reads_the_primary_even_before_it_writes(tmp_path: Path) -> None:
    async with await _kernel(tmp_path).boot() as booted:
        scope_factory = await booted.container.get(ScopeFactoryInterface)

        async with own_unit_session(scope_factory, primary=True):
            assert stick_to_primary_var.get() is True

        assert stick_to_primary_var.get() is False


async def test_a_primary_unit_puts_back_what_the_unit_around_it_read(tmp_path: Path) -> None:
    async with await _kernel(tmp_path).boot() as booted:
        scope_factory = await booted.container.get(ScopeFactoryInterface)

        # The unit around this one wrote, and so reads the primary: the block
        # must end on the primary for it, not on the replicas.
        outer = stick_to_primary_var.set(True)
        try:
            async with own_unit_session(scope_factory, primary=True):
                assert stick_to_primary_var.get() is True

            assert stick_to_primary_var.get() is True
        finally:
            stick_to_primary_var.reset(outer)


async def test_a_unit_of_ones_own_reads_the_replicas_until_it_writes(tmp_path: Path) -> None:
    async with await _kernel(tmp_path).boot() as booted:
        scope_factory = await booted.container.get(ScopeFactoryInterface)

        async with own_unit_session(scope_factory):
            # What the stickiness participant starts every unit on. This
            # kernel's connections have no replicas, so the participant is not
            # registered and the contextvar holds its own default — which
            # reads the replicas too. Routing a real replica needs a server
            # with a lagging one, more than a SQLite file can give.
            assert stick_to_primary_var.get() is False
