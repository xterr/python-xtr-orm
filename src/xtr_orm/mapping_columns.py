"""Which column of a table each attribute of a model is kept in."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Mapping

    from sqlalchemy import Table

__all__ = ["columns"]


def columns(table: Table, fields: Mapping[str, str]) -> dict[str, object]:
    """Return which column of ``table`` each attribute named by ``fields`` is."""
    return {attribute: table.c[column] for attribute, column in fields.items()}
