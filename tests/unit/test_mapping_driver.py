"""The tables a driver of shipped models builds, and the mapping onto them."""

from __future__ import annotations

from contextlib import contextmanager
from typing import TYPE_CHECKING, final

import pytest
from sqlalchemy import Column, Integer, MetaData, String, Table
from sqlalchemy.orm import class_mapper
from sqlalchemy.orm.exc import UnmappedClassError

from xtr_orm import (
    InvalidArgumentError,
    MappingDriver,
    MappingDriverInterface,
    ModelMapping,
)

if TYPE_CHECKING:
    from collections.abc import Generator


@final
class _Token:
    """A model a test ships."""


@final
class _Note:
    """Another model a test ships."""


@final
class _AppToken:
    """The class an application reads a shipped model's rows into instead."""

    __slots__ = ()


def _token_table(metadata: MetaData, prefix: str) -> Table:
    return Table(
        f"{prefix}token",
        metadata,
        Column("id", Integer, primary_key=True),
        Column("label", String(64), nullable=False),
    )


def _note_table(metadata: MetaData, prefix: str) -> Table:
    return Table(f"{prefix}note", metadata, Column("id", Integer, primary_key=True))


#: Where a token's attributes live, in the table the test ships for it.
_TOKEN: dict[str, str] = {"_identifier": "id", "_label": "label"}

#: Where a note's attributes live, in the table the test ships for it.
_NOTE: dict[str, str] = {"_identifier": "id"}


def _driver(
    *,
    table_prefix: str = "toy_",
    token_class: type[object] | None = _Token,
    note_class: type[object] | None = _Note,
) -> MappingDriver:
    """Return the driver of a test deployment keeping these classes."""
    return MappingDriver(
        table_prefix,
        (
            ModelMapping(_Token, token_class, f"{table_prefix}token", _token_table, _TOKEN),
            ModelMapping(_Note, note_class, f"{table_prefix}note", _note_table, _NOTE),
        ),
        refusal=InvalidArgumentError,
    )


@contextmanager
def _loaded(driver: MappingDriver, metadata: MetaData | None = None) -> Generator[MetaData]:
    """Load ``driver`` into definitions, then unmap what it mapped.

    The mapping lives on the model classes, which the process shares, so a
    test that left it behind would decide what the next one is mapped
    against.
    """
    definitions = metadata if metadata is not None else MetaData()
    _ = driver.load_metadata(definitions)
    try:
        yield definitions
    finally:
        driver._dispose()


def test_it_declares_the_mapping_driver_contract() -> None:
    assert isinstance(_driver(), MappingDriverInterface)


def test_every_table_of_a_deployment_keeping_the_shipped_models_is_loaded() -> None:
    with _loaded(_driver()) as metadata:
        assert set(metadata.tables) == {"toy_token", "toy_note"}


def test_the_prefix_names_every_table() -> None:
    with _loaded(_driver(table_prefix="app_")) as metadata:
        assert set(metadata.tables) == {"app_token", "app_note"}


def test_the_shipped_models_are_mapped_onto_their_tables() -> None:
    with _loaded(_driver()) as metadata:
        assert class_mapper(_Token).local_table is metadata.tables["toy_token"]
        assert class_mapper(_Note).local_table is metadata.tables["toy_note"]


def test_the_names_loaded_are_the_ones_reported() -> None:
    driver = _driver()
    metadata = MetaData()
    try:
        added = driver.load_metadata(metadata)

        assert set(added) == set(metadata.tables)
    finally:
        driver._dispose()


def test_loading_twice_adds_nothing_and_reports_nothing() -> None:
    driver = _driver()
    metadata = MetaData()
    try:
        _ = driver.load_metadata(metadata)
        before = set(metadata.tables)

        assert driver.load_metadata(metadata) == ()
        assert set(metadata.tables) == before
    finally:
        driver._dispose()


def test_a_model_the_application_maps_gets_no_shipped_table() -> None:
    with _loaded(_driver(token_class=_AppToken)) as metadata:
        assert set(metadata.tables) == {"toy_note"}


def test_a_model_kept_nowhere_gets_no_table() -> None:
    with _loaded(_driver(note_class=None)) as metadata:
        assert set(metadata.tables) == {"toy_token"}


def test_a_model_already_mapped_onto_another_table_is_refused_naming_both() -> None:
    first = _driver()
    second = _driver(table_prefix="other_")
    try:
        _ = first.load_metadata(MetaData())

        with pytest.raises(InvalidArgumentError) as refused:
            _ = second.load_metadata(MetaData())

        assert "_Token" in str(refused.value)
        assert "toy_token" in str(refused.value)
        assert "other_token" in str(refused.value)
    finally:
        second._dispose()
        first._dispose()


def test_disposing_unmaps_what_the_driver_mapped() -> None:
    driver = _driver()
    _ = driver.load_metadata(MetaData())

    driver._dispose()

    with pytest.raises(UnmappedClassError):
        _ = class_mapper(_Token)


def test_a_disposed_driver_can_be_loaded_again() -> None:
    driver = _driver()
    _ = driver.load_metadata(MetaData())
    driver._dispose()

    with _loaded(driver) as metadata:
        assert class_mapper(_Token).local_table is metadata.tables["toy_token"]
