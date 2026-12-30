"""Pagination that all lists share."""

from math import ceil
from typing import Annotated

from fastapi import Query
from pydantic import BaseModel, Field

PAGE_SIZE = 50

Page = Annotated[
    int,
    Query(
        ge=1, description=f"Page number. A page contains up to {PAGE_SIZE} elements."
    ),
]


class Pagination(BaseModel):
    """Each list has its own version with a description of `total_items`."""

    page: int = Field(description="Current page.", examples=[1])
    total_pages: int = Field(description="Total number of pages.", examples=[1])
    total_items: int


def get_page(items: list, page: int) -> dict:
    start = (page - 1) * PAGE_SIZE
    return {
        "items": items[start : start + PAGE_SIZE],
        "pagination": {
            "page": page,
            "total_pages": ceil(len(items) / PAGE_SIZE),
            "total_items": len(items),
        },
    }
