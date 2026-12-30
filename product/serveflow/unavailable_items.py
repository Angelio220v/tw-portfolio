"""Unavailable items: menu items that guests temporarily can't order."""

from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter
from pydantic import BaseModel, Field

from . import sample_ids as ids
from .errors import INVALID_QUERY, ApiError, error_response
from .locations import LOCATION_NOT_FOUND, LocationId, find_location
from .menu_items import MenuItemId, find_menu_item
from .menus import is_sold_in_location
from .pagination import Page, Pagination, get_page
from .schemas import id_field

router = APIRouter(
    prefix="/locations/{location_id}/unavailable-items", tags=["Unavailable items"]
)


class UnavailableItem(BaseModel):
    menu_item_id: UUID = id_field("Menu item ID.", ids.BURGER)
    unavailable_since: datetime = Field(
        description="Time when the menu item became unavailable, in UTC.",
        examples=["2026-12-29T12:20:00Z"],
    )


class UnavailableItemPagination(Pagination):
    total_items: int = Field(
        description="Total number of unavailable items.", examples=[1]
    )


class UnavailableItemList(BaseModel):
    items: list[UnavailableItem] = Field(
        description="Unavailable items on this page."
    )
    pagination: UnavailableItemPagination


UNAVAILABLE_ITEMS = {
    ids.RIGA_CENTER: [
        UnavailableItem(
            menu_item_id=ids.BURGER,
            unavailable_since=datetime(2026, 12, 29, 12, 20, tzinfo=timezone.utc),
        )
    ]
}

LOCATION_OR_ITEM_NOT_FOUND = error_response(
    "The location (`location_not_found`) or the menu item "
    "(`menu_item_not_found`) doesn't exist in your organization.",
    "menu_item_not_found",
    f"Menu item {ids.UNKNOWN} doesn't exist.",
)
NOT_SOLD_IN_LOCATION = error_response(
    "The menu item isn't in any menu that the location uses.",
    "menu_item_not_in_location",
    f"Menu item {ids.TIRAMISU} isn't in any menu of location {ids.RIGA_CENTER}.",
)


def check_item_in_location(location_id: UUID, menu_item_id: UUID) -> None:
    find_location(location_id)
    find_menu_item(menu_item_id)
    if not is_sold_in_location(menu_item_id, location_id):
        raise ApiError(
            409,
            "menu_item_not_in_location",
            f"Menu item {menu_item_id} isn't in any menu of location {location_id}.",
        )


@router.get(
    "",
    operation_id="listUnavailableItems",
    summary="List unavailable items",
    response_description="List of unavailable items.",
    responses={404: LOCATION_NOT_FOUND, 422: INVALID_QUERY},
)
def list_unavailable_items(
    location_id: LocationId, page: Page = 1
) -> UnavailableItemList:
    """Returns the menu items that guests can't order in the location at
    the moment."""
    find_location(location_id)
    return UnavailableItemList(
        **get_page(UNAVAILABLE_ITEMS.get(location_id, []), page)
    )


@router.put(
    "/{menu_item_id}",
    operation_id="markItemUnavailable",
    summary="Mark a menu item as unavailable",
    response_description="The unavailable item.",
    responses={404: LOCATION_OR_ITEM_NOT_FOUND, 409: NOT_SOLD_IN_LOCATION},
)
def mark_item_unavailable(
    location_id: LocationId, menu_item_id: MenuItemId
) -> UnavailableItem:
    """Removes a menu item from all sales channels of the location. Other
    locations continue to sell it.

    If the menu item is already unavailable, nothing changes.
    """
    check_item_in_location(location_id, menu_item_id)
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
    responses={404: LOCATION_OR_ITEM_NOT_FOUND, 409: NOT_SOLD_IN_LOCATION},
)
def mark_item_available(location_id: LocationId, menu_item_id: MenuItemId) -> None:
    """Returns a menu item to the sales channels of the location whose menus
    include it.

    If the menu item is already available, nothing changes.
    """
    check_item_in_location(location_id, menu_item_id)
