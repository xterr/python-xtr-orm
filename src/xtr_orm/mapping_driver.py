"""The tables a library's shipped models are mapped onto, once a deployment is known."""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, override

from sqlalchemy.orm import class_mapper, registry
from sqlalchemy.orm.exc import UnmappedClassError

from .mapped_table import mapped_table
from .mapping_columns import columns
from .mapping_driver_interface import MappingDriverInterface

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping, Sequence

    from sqlalchemy import MetaData, Table

    from .model_mapping import ModelMapping

__all__ = ["MappingDriver"]


class MappingDriver(MappingDriverInterface):
    """Builds a library's tables and maps its shipped models onto them.

    One table per shipped model, each named under the prefix the deployment
    chose, built only where the shipped class is the one configured for its
    model: an application bringing its own class maps that class's table
    itself — with the model's mapping mixin for the columns — and the driver
    leaves the shipped table out. A model the deployment keeps no record of
    at all is given no table either.

    Both halves happen in :meth:`load_metadata` — the tables join the
    definitions it is handed, and the models are mapped against those very
    tables — because that is the one moment both are known: the definitions
    belong to the connection the application chose.

    The mapping goes into a registry of this driver's own, so
    :meth:`_dispose` takes back exactly what this driver installed and
    leaves an application's own classes mapped. One deployment per process:
    a second driver mapping a shipped model onto a different table is
    refused rather than silently losing to the first — with the error this
    driver was handed on construction, so a library keeps raising its own.
    """

    __slots__: ClassVar[tuple[str, ...]] = (
        "_refusal",
        "_registry",
        "_shipped_models",
        "_table_prefix",
    )

    _table_prefix: str
    _shipped_models: tuple[ModelMapping, ...]
    _refusal: Callable[[str], Exception]
    _registry: registry

    def __init__(
        self,
        table_prefix: str,
        shipped_models: Sequence[ModelMapping],
        *,
        refusal: Callable[[str], Exception],
    ) -> None:
        """Build the tables of the models a library ships, under ``table_prefix``.

        Args:
            table_prefix: What every table name starts with.
            shipped_models: The models the library ships, each with the class
                configured for it, its table and the columns its attributes
                are kept in.
            refusal: What raises the error when a shipped model is already
                mapped onto another table: handed the message, so a library
                keeps refusing with its own error.
        """
        self._table_prefix = table_prefix
        self._shipped_models = tuple(shipped_models)
        self._refusal = refusal
        self._registry = registry()

    @override
    def load_metadata(self, metadata: MetaData, /) -> tuple[str, ...]:
        """Add this deployment's tables to ``metadata``, and map the shipped models onto them.

        A table already there is left as it is, left out of the answer, and
        mapped against — so loading twice changes nothing and says so, and
        the repositories always work on the very tables the connection
        migrates.
        """
        known = set(metadata.tables)
        self._load(metadata)

        return tuple(name for name in metadata.tables if name not in known)

    def _dispose(self) -> None:
        """Unmap the models this driver mapped, and nothing else.

        Kept to itself because a process that builds one deployment never
        needs it: it is for a test run, which builds many. An application's
        own classes are mapped in a registry of their own and stay mapped. The
        registry is replaced rather than only emptied, so the one that held
        the mapping is let go of, and this driver can be loaded again.
        """
        self._registry.dispose()
        self._registry = registry()

    def _load(self, metadata: MetaData) -> None:
        """Build and map each table whose shipped class is the one configured."""
        for model, configured, name, build, fields in self._shipped_models:
            if configured is not model:
                continue
            known = metadata.tables.get(name)
            table = build(metadata, self._table_prefix) if known is None else known
            self._map(model, table, fields)

    def _map(self, model: type[object], table: Table, fields: Mapping[str, str]) -> None:
        """Map ``model`` onto ``table``, unless it is mapped onto it already."""
        if self._mapped_onto(model, table):
            return
        _ = self._registry.map_imperatively(model, table, properties=columns(table, fields))

    def _mapped_onto(self, model: type[object], table: Table) -> bool:
        """Tell whether ``model`` is already mapped onto ``table``.

        Raises:
            The error ``refusal`` builds: When it is mapped onto a different
                table. The mapping lives on the class, so two deployments in
                one process cannot both have it; the first one built keeps
                it, and this says so instead of leaving the second to write
                through tables belonging to the first.
        """
        try:
            mapper = class_mapper(model)
        except UnmappedClassError:
            return False
        if mapper.local_table is table:
            return True

        raise self._refusal(
            f"{model.__name__} is already mapped onto {mapped_table(model).fullname!r}, so it "
            f"cannot also be mapped onto {table.fullname!r}; one deployment of this package per "
            "process.",
        )
