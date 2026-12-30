"""Which menu items are unavailable in each location. Menus and unavailable items
use this data."""

from datetime import datetime, timezone
from uuid import UUID

from pydantic import BaseModel, Field

from . import sample_ids as ids
from .schemas import id_field


class UnavailableItem(BaseModel):
    menu_item_id: UUID = id_field("Menu item ID.", ids.BURGER)
    unavailable_since: datetime = Field(
        description="Time when the menu item became unavailable, in UTC.",
        examples=["2026-12-29T12:20:00Z"],
    )


UNAVAILABLE_ITEMS = {
    ids.RIGA_CENTER: [
        UnavailableItem(
            menu_item_id=ids.BURGER,
            unavailable_since=datetime(2026, 12, 29, 12, 20, tzinfo=timezone.utc),
        )
    ]
}


def is_unavailable(menu_item_id: UUID, location_id: UUID) -> bool:
    return any(
        item.menu_item_id == menu_item_id
        for item in UNAVAILABLE_ITEMS.get(location_id, [])
    )
