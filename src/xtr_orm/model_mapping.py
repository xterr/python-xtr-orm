"""One model a library ships, and the table a deployment maps it onto."""

from __future__ import annotations

from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    from sqlalchemy import MetaData, Table

__all__ = ["ModelMapping"]


class ModelMapping(NamedTuple):
    """One model a library ships, and how a deployment maps it onto its table.

    A shipped model is mapped only where the deployment keeps it — the class
    configured for the model is the shipped one — so both classes travel
    together, beside the table named and built for the model and the columns
    its attributes are kept in.
    """

    model: type[object]
    """The model the library ships."""

    configured_class: type[object] | None
    """The class the deployment reads the model's rows into, or `None` when it keeps none."""

    table_name: str
    """What the table is called under the deployment's prefix."""

    build: Callable[[MetaData, str], Table]
    """What builds the table, handed the definitions to join and the prefix."""

    fields: Mapping[str, str]
    """Where each attribute of the model lives: the attribute, and the column keeping it."""
