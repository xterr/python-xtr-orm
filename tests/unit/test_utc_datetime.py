"""Unit tests for :class:`xtr_orm.utc_datetime.UtcDateTime`."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta, timezone
from typing import TYPE_CHECKING

import pytest
from sqlalchemy import Column, MetaData, String, Table, select
from sqlalchemy.dialects import sqlite
from sqlalchemy.ext.asyncio import create_async_engine
from xtr_clock import DatePoint

from xtr_orm.exception import InvalidArgumentError
from xtr_orm.utc_datetime import UtcDateTime

if TYPE_CHECKING:
    from pathlib import Path

_DIALECT = sqlite.dialect()

#: Two hours east of UTC: an instant read there is two hours ahead on the wall clock.
_EAST = timezone(timedelta(hours=2))


def test_an_instant_is_handed_to_the_driver_as_a_plain_naive_utc_datetime() -> None:
    bound = UtcDateTime().process_bind_param(datetime(2026, 12, 8, 11, 30, tzinfo=_EAST), _DIALECT)

    assert type(bound) is datetime
    assert bound == datetime(2026, 12, 8, 9, 30)  # noqa: DTZ001 -- naive UTC is what the driver gets


def test_a_clocks_reading_is_handed_over_as_a_plain_datetime_too() -> None:
    reading = DatePoint.from_datetime(datetime(2026, 12, 8, 9, 30, tzinfo=UTC))

    bound = UtcDateTime().process_bind_param(reading, _DIALECT)

    assert type(bound) is datetime


def test_nothing_is_bound_as_nothing() -> None:
    assert UtcDateTime().process_bind_param(None, _DIALECT) is None


def test_an_instant_with_no_time_zone_is_refused() -> None:
    naive = datetime(2026, 12, 8, 9, 30)  # noqa: DTZ001 -- the refusal is the point

    with pytest.raises(InvalidArgumentError, match="carries no time zone"):
        _ = UtcDateTime().process_bind_param(naive, _DIALECT)


def test_what_was_stored_comes_back_as_utc() -> None:
    stored = datetime(2026, 12, 8, 9, 30)  # noqa: DTZ001 -- what a driver hands back

    read = UtcDateTime().process_result_value(stored, _DIALECT)

    assert read == datetime(2026, 12, 8, 9, 30, tzinfo=UTC)
    assert read is not None
    assert read.tzinfo is UTC


def test_nothing_stored_comes_back_as_nothing() -> None:
    assert UtcDateTime().process_result_value(None, _DIALECT) is None


@pytest.mark.anyio
async def test_an_instant_survives_a_round_trip_through_a_database(tmp_path: Path) -> None:
    metadata = MetaData()
    table = Table(
        "round_trip",
        metadata,
        Column("identifier", String(8), primary_key=True),
        Column("instant", UtcDateTime(), nullable=True),
    )
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'round-trip.sqlite'}")
    try:
        async with engine.begin() as connection:
            await connection.run_sync(metadata.create_all)
            _ = await connection.execute(
                table.insert().values(
                    identifier="one",
                    instant=datetime(2026, 12, 8, 11, 30, tzinfo=_EAST),
                ),
            )
            read = await connection.execute(select(table.c["instant"]))

            assert read.scalar_one() == datetime(2026, 12, 8, 9, 30, tzinfo=UTC)
    finally:
        await engine.dispose()
