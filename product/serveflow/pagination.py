"""Pagination parameters that all lists share."""

from typing import Annotated

from fastapi import Query

Limit = Annotated[
    int, Query(ge=1, le=100, description="Maximum number of results to return.")
]
Offset = Annotated[int, Query(ge=0, description="Number of results to skip.")]
