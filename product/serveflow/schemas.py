"""Base model for requests that change only some fields."""

from pydantic import BaseModel, ConfigDict


def hide_defaults(schema: dict) -> None:
    """Remove `default: null`: the API doesn't accept null in these fields."""
    for field in schema["properties"].values():
        field.pop("default", None)


class Changes(BaseModel):
    model_config = ConfigDict(json_schema_extra=hide_defaults)
