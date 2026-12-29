"""Unavailable items: menu items that guests temporarily can't order."""

from datetime import datetime, timezone

from fastapi import APIRouter
from pydantic import BaseModel, Field

from .errors import error_response
from .locations import LOCATION_NOT_FOUND, LocationId, find_location
from .menu_items import MenuItemId, find_menu_item

router = APIRouter(
    prefix="/locations/{location_id}/unavailable-items", tags=["Unavailable items"]
)


class UnavailableItem(BaseModel):
    menu_item_id: str = Field(description="Menu item ID.", examples=["item_001"])
    unavailable_since: datetime = Field(
        description="Time when the menu item became unavailable, in UTC.",
        examples=["2026-12-29T12:20:00Z"],
    )


class UnavailableItemList(BaseModel):
    items: list[UnavailableItem] = Field(
        description="All unavailable items of the location."
    )


UNAVAILABLE_ITEMS = {
    "loc_001": [
        UnavailableItem(
            menu_item_id="item_001",
            unavailable_since=datetime(2026, 12, 29, 12, 20, tzinfo=timezone.utc),
        )
    ]
}

LOCATION_OR_ITEM_NOT_FOUND = error_response(
    "The location (`location_not_found`) or the menu item "
    "(`menu_item_not_found`) doesn't exist in your organization.",
    "menu_item_not_found",
    "Menu item item_999 doesn't exist.",
)


@router.get(
    "",
    operation_id="listUnavailableItems",
    summary="List unavailable items",
    response_description="Unavailable items of the location.",
    responses={404: LOCATION_NOT_FOUND},
)
def list_unavailable_items(location_id: LocationId) -> UnavailableItemList:
    """Returns the menu items that guests can't order in the location now."""
    find_location(location_id)
    return UnavailableItemList(items=UNAVAILABLE_ITEMS.get(location_id, []))


@router.put(
    "/{menu_item_id}",
    operation_id="markItemUnavailable",
    summary="Mark a menu item as unavailable",
    response_description="The unavailable item.",
    responses={404: LOCATION_OR_ITEM_NOT_FOUND},
)
def mark_item_unavailable(
    location_id: LocationId, menu_item_id: MenuItemId
) -> UnavailableItem:
    """Removes a menu item from all sales channels of the location. Other
    locations continue to sell it.

    If the menu item is already unavailable, nothing changes.
    """
    find_location(location_id)
    find_menu_item(menu_item_id)
    for item in UNAVAILABLE_ITEMS.get(location_id, []):
        if item.menu_item_id == menu_item_id:
            return item
    return UnavailableItem(
        menu_item_id=menu_item_id,
        unavailable_since=datetime.now(timezone.utc).replace(microsecond=0),
    )


@router.delete(
    "/{menu_item_id}",
    status_code=204,
    operation_id="markItemAvailable",
    summary="Mark a menu item as available",
    response_description="The menu item is available.",
    responses={404: LOCATION_OR_ITEM_NOT_FOUND},
)
def mark_item_available(location_id: LocationId, menu_item_id: MenuItemId) -> None:
    """Returns a menu item to the sales channels of the location whose menus
    include it.

    If the menu item is already available, nothing changes.
    """
    find_location(location_id)
    find_menu_item(menu_item_id)
