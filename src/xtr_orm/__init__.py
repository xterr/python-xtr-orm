"""Databases for async applications: engines, sessions and versioned schema migrations.

A :class:`~xtr_orm.migrations.Migrator` runs one database's revisions, a
:class:`~xtr_orm.database.DatabaseManager` creates and drops the database
itself, and a :class:`ConnectionRegistry` names every connection an
application has. The bundle in :mod:`xtr_orm.bundle` builds all of them, and
the engines and sessions, from one configuration — and a library bringing its
own tables hands them over as a :class:`MappingDriverInterface`.

Work that must not ride the request's unit of work opens one of its own
through :func:`own_unit_session`, and :class:`UtcDateTime` settles an instant
in UTC whatever the database keeps. A library shipping models maps them
through a :class:`MappingDriver`, :func:`mapped_table` names the table one
was mapped onto, and :func:`columns` pairs its attributes with the columns
keeping them.
"""

from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version

from .connection_registry import DEFAULT_CONNECTION, ConnectionRegistry
from .database import DatabaseManager
from .exception import (
    InvalidArgumentError,
    MigrationError,
    MissingDatabaseError,
    OrmError,
    SessionUnavailableError,
    UnknownConnectionError,
    UnsupportedDatabaseError,
)
from .mapped_table import mapped_table
from .mapping_columns import columns
from .mapping_driver import MappingDriver
from .mapping_driver_interface import MappingDriverInterface
from .migrations import (
    AvailableMigration,
    Direction,
    ExecutedMigration,
    ExecutionResult,
    MigrationPlan,
    MigrationsConfig,
    MigrationStatus,
    Migrator,
)
from .model_mapping import ModelMapping
from .unit_session import own_unit_session
from .utc_datetime import UtcDateTime

try:
    __version__ = version("xtr-orm")
except PackageNotFoundError:  # pragma: no cover
    # Imported from a source tree with no installed distribution: there is no
    # metadata to read. Having no version is better than refusing to import.
    __version__ = "0+unknown"

__all__ = [
    "DEFAULT_CONNECTION",
    "AvailableMigration",
    "ConnectionRegistry",
    "DatabaseManager",
    "Direction",
    "ExecutedMigration",
    "ExecutionResult",
    "InvalidArgumentError",
    "MappingDriver",
    "MappingDriverInterface",
    "MigrationError",
    "MigrationPlan",
    "MigrationStatus",
    "MigrationsConfig",
    "Migrator",
    "MissingDatabaseError",
    "ModelMapping",
    "OrmError",
    "SessionUnavailableError",
    "UnknownConnectionError",
    "UnsupportedDatabaseError",
    "UtcDateTime",
    "__version__",
    "columns",
    "mapped_table",
    "own_unit_session",
]
