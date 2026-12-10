"""Which column of a table each attribute of a model is kept in."""

from __future__ import annotations

from sqlalchemy import Column, Integer, MetaData, String, Table

from xtr_orm import columns


def _table() -> Table:
    return Table(
        "toy",
        MetaData(),
        Column("identifier", String(16), primary_key=True),
        Column("usage_count", Integer(), nullable=False),
    )


def test_each_attribute_is_handed_the_column_named_after_it() -> None:
    table = _table()

    paired = columns(table, {"_identifier": "identifier", "_usage_count": "usage_count"})

    assert paired == {
        "_identifier": table.c["identifier"],
        "_usage_count": table.c["usage_count"],
    }


def test_naming_nothing_maps_nothing() -> None:
    assert columns(_table(), {}) == {}
