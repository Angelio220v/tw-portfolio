"""Menus: what sales channels sell and for how much."""

from typing import Annotated, Literal

from fastapi import APIRouter, Path
from pydantic import BaseModel, Field

from .errors import INVALID_REQUEST, ApiError, error_response, invalid_request
from .menu_items import MenuItemId, find_menu_item
from .pagination import Limit, Offset

router = APIRouter(prefix="/menus", tags=["Menus"])

MenuId = Annotated[str, Path(description="Menu ID.", examples=["menu_002"])]


class SalesChannel(BaseModel):
    location_id: str = Field(
        description="Location that the sales channel belongs to.",
        examples=["loc_001"],
    )
    type: Literal["dining_room", "counter", "kiosk", "aggregator"] = Field(
        description="Type of the sales channel.", examples=["aggregator"]
    )
    name: str = Field(
        description="Name of the sales channel.", examples=["Bolt Food"]
    )


PriceValue = Annotated[
    str,
    Field(
        pattern=r"^\d+(\.\d{1,2})?$",
        description="Price in the currency of the menu.",
        examples=["9.50"],
    ),
]


class Price(BaseModel):
    price: PriceValue


class PricedMenuItem(BaseModel):
    menu_item_id: str = Field(description="Menu item ID.", examples=["item_001"])
    price: PriceValue


class MenuSummary(BaseModel):
    id: str = Field(description="Menu ID.", examples=["menu_002"])
    name: str = Field(description="Menu name.", examples=["Delivery menu"])
    currency: str = Field(
        description="Three-letter currency code (ISO 4217) of all prices in the menu.",
        examples=["EUR"],
    )


class Menu(MenuSummary):
    sales_channels: list[SalesChannel] = Field(
        description="Sales channels that use the menu. You choose the menu of a "
        "delivery aggregator in its connection, and the menus of other sales "
        "channels in the management console."
    )
    items: list[PricedMenuItem] = Field(
        description="Menu items in the menu with their prices."
    )


class MenuList(BaseModel):
    items: list[MenuSummary] = Field(description="Menus on this page.")
    total: int = Field(description="Number of menus on all pages.", examples=[2])


MENUS = [
    Menu(
        id="menu_001",
        name="Restaurant menu",
        currency="EUR",
        sales_channels=[
            SalesChannel(location_id="loc_001", type="dining_room", name="Dining room"),
            SalesChannel(location_id="loc_001", type="counter", name="Counter"),
            SalesChannel(location_id="loc_002", type="dining_room", name="Dining room"),
        ],
        items=[
            PricedMenuItem(menu_item_id="item_001", price="8.50"),
            PricedMenuItem(menu_item_id="item_002", price="3.00"),
        ],
    ),
    Menu(
        id="menu_002",
        name="Delivery menu",
        currency="EUR",
        sales_channels=[
            SalesChannel(location_id="loc_001", type="aggregator", name="Bolt Food"),
            SalesChannel(location_id="loc_002", type="aggregator", name="Bolt Food"),
        ],
        items=[PricedMenuItem(menu_item_id="item_001", price="9.50")],
    ),
]

MENU_NOT_FOUND = error_response(
    "The menu doesn't exist in your organization.",
    "menu_not_found",
    "Menu menu_999 doesn't exist.",
)
MENU_OR_ITEM_NOT_FOUND = error_response(
    "The menu (`menu_not_found`) or the menu item (`menu_item_not_found`) "
    "doesn't exist in your organization.",
    "menu_not_found",
    "Menu menu_999 doesn't exist.",
)


def find_menu(menu_id: str) -> Menu:
    for menu in MENUS:
        if menu.id == menu_id:
            return menu
    raise ApiError(404, "menu_not_found", f"Menu {menu_id} doesn't exist.")


@router.get(
    "",
    operation_id="listMenus",
    summary="List menus",
    response_description="A page of menus.",
    responses={422: INVALID_REQUEST},
)
def list_menus(limit: Limit = 20, offset: Offset = 0) -> MenuList:
    """Returns the menus of your organization without their menu items and
    sales channels. To see them, get one menu."""
    page = [
        MenuSummary(id=menu.id, name=menu.name, currency=menu.currency)
        for menu in MENUS[offset : offset + limit]
    ]
    return MenuList(items=page, total=len(MENUS))


@router.get(
    "/{menu_id}",
    operation_id="getMenu",
    summary="Get a menu",
    response_description="The menu.",
    responses={404: MENU_NOT_FOUND},
)
def get_menu(menu_id: MenuId) -> Menu:
    """Returns a menu with its menu items, prices, and the sales channels that
    use it."""
    return find_menu(menu_id)


@router.put(
    "/{menu_id}/items/{menu_item_id}",
    operation_id="setMenuItemPrice",
    summary="Add a menu item to a menu",
    response_description="The menu item with its price.",
    responses={
        404: MENU_OR_ITEM_NOT_FOUND,
        422: invalid_request(
            r"price: String should match pattern '^\d+(\.\d{1,2})?$'"
        ),
    },
)
def set_menu_item_price(
    menu_id: MenuId, menu_item_id: MenuItemId, body: Price
) -> PricedMenuItem:
    """Adds a menu item to a menu and sets its price. If the menu item is
    already in the menu, changes the price.

    The change applies to all sales channels that use the menu. To see them,
    get the menu. Existing orders keep their prices.
    """
    find_menu(menu_id)
    find_menu_item(menu_item_id)
    return PricedMenuItem(menu_item_id=menu_item_id, price=body.price)


@router.delete(
    "/{menu_id}/items/{menu_item_id}",
    status_code=204,
    operation_id="removeMenuItemFromMenu",
    summary="Remove a menu item from a menu",
    response_description="The menu item isn't in the menu.",
    responses={404: MENU_OR_ITEM_NOT_FOUND},
)
def remove_menu_item_from_menu(menu_id: MenuId, menu_item_id: MenuItemId) -> None:
    """Removes a menu item from a menu. The sales channels that use the menu
    stop selling it.

    The menu item itself isn't deleted and stays in other menus.
    """
    find_menu(menu_id)
    find_menu_item(menu_item_id)
