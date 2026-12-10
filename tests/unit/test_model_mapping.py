"""One model a library ships, and the table a deployment maps it onto."""

from __future__ import annotations

from sqlalchemy import Column, Integer, MetaData, Table

from xtr_orm import ModelMapping


def _token_table(metadata: MetaData, prefix: str) -> Table:
    return Table(f"{prefix}token", metadata, Column("id", Integer, primary_key=True))


def test_one_mapping_names_each_of_its_parts() -> None:
    fields = {"_identifier": "id"}

    mapping = ModelMapping(object, None, "toy_token", _token_table, fields)

    assert mapping.model is object
    assert mapping.configured_class is None
    assert mapping.table_name == "toy_token"
    assert mapping.build is _token_table
    assert mapping.fields == fields
