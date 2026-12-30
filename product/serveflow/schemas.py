"""Shared parts of the data models."""

from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


def id_field(description: str, example: UUID) -> Any:
    return Field(description=description, examples=[str(example)])


def nullable(schema: dict) -> None:
    """Show a field that can be null as `string or null`, not as `Any of`."""
    value, _null = schema.pop("anyOf")
    schema.update(value | {"type": [value["type"], "null"]})


def hide_defaults(schema: dict) -> None:
    """Remove `default: null`: the API doesn't accept null in these fields."""
    for field in schema["properties"].values():
        field.pop("default", None)


class Changes(BaseModel):
    """Base model for requests that change only some fields."""

    model_config = ConfigDict(json_schema_extra=hide_defaults)
