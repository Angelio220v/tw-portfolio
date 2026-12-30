"""Menus: what sales channels sell and for how much."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Path, Query
from pydantic import BaseModel, Field
from pydantic.json_schema import SkipJsonSchema

from . import sample_ids as ids
from .availability import is_unavailable
from .errors import INVALID_QUERY, ApiError, error_response, invalid_request
from .locations import find_location
from .menu_items import MenuItemId, find_menu_item
from .pagination import Page, Pagination, get_page
from .sales_channels import SALES_CHANNELS, SalesChannel
from .schemas import id_field

router = APIRouter(prefix="/menus", tags=["Menus"])

MenuId = Annotated[
    UUID, Path(description="Menu ID.", examples=[str(ids.DELIVERY_MENU)])
]


class MenuSalesChannel(SalesChannel):
    location_id: UUID = id_field(
        "Location that the sales channel belongs to.", ids.RIGA_CENTER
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
    menu_item_id: UUID = id_field("Menu item ID.", ids.BURGER)
    price: PriceValue


class MenuSummary(BaseModel):
    id: UUID = id_field("Menu ID.", ids.DELIVERY_MENU)
    name: str = Field(description="Menu name.", examples=["Delivery menu"])
    currency: str = Field(
        description="Three-letter currency code (ISO 4217) of all prices in the menu.",
        examples=["EUR"],
    )


class Menu(MenuSummary):
    sales_channels: list[MenuSalesChannel] = Field(
        description="Sales channels that use the menu. You choose the menu of a "
        "delivery aggregator in its connection, and the menus of other sales "
        "channels in the management console."
    )
    items: list[PricedMenuItem] = Field(
        description="Active menu items with their prices."
    )


class MenuPagination(Pagination):
    total_items: int = Field(description="Total number of menus.", examples=[2])


class MenuList(BaseModel):
    items: list[MenuSummary] = Field(description="Menus on this page.")
    pagination: MenuPagination


def channels_with_menu(menu_id: UUID) -> list[MenuSalesChannel]:
    return [
        MenuSalesChannel(
            id=channel.id,
            type=channel.type,
            name=channel.name,
            location_id=channel.location_id,
        )
        for channel in SALES_CHANNELS
        if channel.menu_id == menu_id
    ]


MENUS = [
    Menu(
        id=ids.RESTAURANT_MENU,
        name="Restaurant menu",
        currency="EUR",
        sales_channels=channels_with_menu(ids.RESTAURANT_MENU),
        items=[
            PricedMenuItem(menu_item_id=ids.BURGER, price="8.50"),
            PricedMenuItem(menu_item_id=ids.LEMONADE, price="3.00"),
            PricedMenuItem(menu_item_id=ids.PUMPKIN_SOUP, price="6.00"),
        ],
    ),
    Menu(
        id=ids.DELIVERY_MENU,
        name="Delivery menu",
        currency="EUR",
        sales_channels=channels_with_menu(ids.DELIVERY_MENU),
        items=[PricedMenuItem(menu_item_id=ids.BURGER, price="9.50")],
    ),
]

MENU_OR_LOCATION_NOT_FOUND = error_response(
    "The menu (`menu_not_found`) or the location (`location_not_found`) "
    "doesn't exist in your organization.",
    "menu_not_found",
    f"Menu {ids.UNKNOWN} doesn't exist.",
)
MENU_OR_ITEM_NOT_FOUND = error_response(
    "The menu (`menu_not_found`) or the menu item (`menu_item_not_found`) "
    "doesn't exist in your organization.",
    "menu_not_found",
    f"Menu {ids.UNKNOWN} doesn't exist.",
)


def find_menu(menu_id: UUID) -> Menu:
    for menu in MENUS:
        if menu.id == menu_id:
            return menu
    raise ApiError(404, "menu_not_found", f"Menu {menu_id} doesn't exist.")


def is_sold_in_location(menu_item_id: UUID, location_id: UUID) -> bool:
    menu_ids = {
        channel.menu_id
        for channel in SALES_CHANNELS
        if channel.location_id == location_id
    }
    return any(
        item.menu_item_id == menu_item_id
        for menu in MENUS
        if menu.id in menu_ids
        for item in menu.items
    )


@router.get(
    "",
    operation_id="listMenus",
    summary="List menus",
    response_description="List of menus.",
    responses={422: INVALID_QUERY},
)
def list_menus(page: Page = 1) -> MenuList:
    """Returns the menus of your organization without their menu items and
    sales channels. To see them, get one menu."""
    return MenuList(**get_page(MENUS, page))


@router.get(
    "/{menu_id}",
    operation_id="getMenu",
    summary="Get a menu",
    response_description="The menu.",
    responses={
        404: MENU_OR_LOCATION_NOT_FOUND,
        422: invalid_request("location_id: Input should be a valid UUID"),
    },
)
def get_menu(
    menu_id: MenuId,
    location_id: Annotated[
        UUID | SkipJsonSchema[None],
        Query(
            description="Leave out the menu items that are unavailable in this "
            "location.",
            examples=[str(ids.OLD_TOWN)],
        ),
    ] = None,
) -> Menu:
    """Returns a menu with its menu items, prices, and the sales channels that
    use it.

    The response includes only `active` menu items. Several locations can use one
    menu, and each location has its own unavailable items. To get only the menu
    items that guests can order in a location at the moment, send its
    `location_id`.

    To see all menu items, including `inactive` ones, list the menu items.
    """
    menu = find_menu(menu_id)
    if location_id is not None:
        find_location(location_id)
    items = [
        item
        for item in menu.items
        if find_menu_item(item.menu_item_id).status == "active"
        and not (location_id and is_unavailable(item.menu_item_id, location_id))
    ]
    return menu.model_copy(update={"items": items})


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
