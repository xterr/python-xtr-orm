"""The table a model was mapped to, which is where its columns are named."""

from __future__ import annotations

from typing import final

import pytest
from sqlalchemy import Column, Integer, MetaData, Table
from sqlalchemy.orm import registry
from sqlalchemy.orm.exc import UnmappedClassError

from xtr_orm import mapped_table


@final
class _Token:
    """A model a test maps onto a table of its own."""


def test_the_table_of_a_mapped_model_is_found() -> None:
    metadata = MetaData()
    table = Table("token", metadata, Column("id", Integer, primary_key=True))
    _ = registry().map_imperatively(_Token, table)

    assert mapped_table(_Token) is table


def test_a_model_nothing_mapped_is_refused() -> None:
    with pytest.raises(UnmappedClassError):
        _ = mapped_table(object)
