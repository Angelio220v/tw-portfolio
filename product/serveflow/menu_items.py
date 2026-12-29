"""Menu items: dishes, drinks, and combos that the organization sells."""

from typing import Annotated

from fastapi import APIRouter, Path, Query
from pydantic import BaseModel, ConfigDict, Field

from .errors import INVALID_REQUEST, ApiError, error_response, invalid_request
from .pagination import Limit, Offset

router = APIRouter(prefix="/menu-items", tags=["Menu items"])

MenuItemId = Annotated[str, Path(description="Menu item ID.", examples=["item_001"])]

Name = Annotated[
    str,
    Field(
        min_length=1,
        description="Name that guests see.",
        examples=["Classic burger"],
    ),
]
Description = Annotated[
    str,
    Field(
        description="Description that guests see.",
        examples=["Beef patty, cheddar, pickles, and house sauce."],
    ),
]
Category = Annotated[
    str,
    Field(
        min_length=1,
        description="Name of the category. It defines which kitchen station "
        "prepares the menu item. You create categories in the management console.",
        examples=["Burgers"],
    ),
]
Allergens = Annotated[
    list[str],
    Field(
        description="Allergens that the menu item contains.",
        examples=[["gluten", "milk"]],
    ),
]
PreparationTime = Annotated[
    int, Field(ge=1, description="Preparation time in minutes.", examples=[15])
]


class NewMenuItem(BaseModel):
    name: Name
    description: Description = ""
    category: Category
    allergens: Allergens = []
    preparation_time: PreparationTime


class MenuItem(BaseModel):
    id: str = Field(description="Menu item ID.", examples=["item_001"])
    name: Name
    description: Description
    category: Category
    allergens: Allergens
    preparation_time: PreparationTime


def hide_defaults(schema: dict) -> None:
    """Remove `default: null`: the API doesn't accept null in these fields."""
    for field in schema["properties"].values():
        field.pop("default", None)


class MenuItemChanges(BaseModel):
    model_config = ConfigDict(json_schema_extra=hide_defaults)

    name: Name = None
    description: Description = None
    category: Category = None
    allergens: Allergens = None
    preparation_time: PreparationTime = None


class MenuItemList(BaseModel):
    items: list[MenuItem] = Field(description="Menu items on this page.")
    total: int = Field(
        description="Number of menu items on all pages.", examples=[2]
    )


MENU_ITEMS = [
    MenuItem(
        id="item_001",
        name="Classic burger",
        description="Beef patty, cheddar, pickles, and house sauce.",
        category="Burgers",
        allergens=["gluten", "milk"],
        preparation_time=15,
    ),
    MenuItem(
        id="item_002",
        name="Lemonade",
        description="Homemade lemonade with mint.",
        category="Drinks",
        allergens=[],
        preparation_time=3,
    ),
]

MENU_ITEM_NOT_FOUND = error_response(
    "The menu item doesn't exist in your organization.",
    "menu_item_not_found",
    "Menu item item_999 doesn't exist.",
)
INVALID_MENU_ITEM = invalid_request(
    "preparation_time: Input should be greater than or equal to 1"
)


def find_menu_item(menu_item_id: str) -> MenuItem:
    for menu_item in MENU_ITEMS:
        if menu_item.id == menu_item_id:
            return menu_item
    raise ApiError(
        404, "menu_item_not_found", f"Menu item {menu_item_id} doesn't exist."
    )


@router.get(
    "",
    operation_id="listMenuItems",
    summary="List menu items",
    response_description="A page of menu items.",
    responses={422: INVALID_REQUEST},
)
def list_menu_items(
    category: Annotated[
        str | None,
        Query(
            description="Return only the menu items of this category.",
            examples=["Burgers"],
        ),
    ] = None,
    limit: Limit = 20,
    offset: Offset = 0,
) -> MenuItemList:
    """Returns the menu items of your organization, including those that
    aren't in any menu."""
    found = [item for item in MENU_ITEMS if category in (None, item.category)]
    return MenuItemList(items=found[offset : offset + limit], total=len(found))


@router.post(
    "",
    status_code=201,
    operation_id="createMenuItem",
    summary="Create a menu item",
    response_description="The new menu item.",
    responses={422: INVALID_MENU_ITEM},
)
def create_menu_item(body: NewMenuItem) -> MenuItem:
    """Creates a menu item.

    Guests can't order a new menu item yet. To start selling it, add it to a
    menu with a price: see **Add a menu item to a menu**.
    """
    return MenuItem(id="item_003", **body.model_dump())


@router.get(
    "/{menu_item_id}",
    operation_id="getMenuItem",
    summary="Get a menu item",
    response_description="The menu item.",
    responses={404: MENU_ITEM_NOT_FOUND},
)
def get_menu_item(menu_item_id: MenuItemId) -> MenuItem:
    """Returns one menu item by its ID."""
    return find_menu_item(menu_item_id)


@router.patch(
    "/{menu_item_id}",
    operation_id="updateMenuItem",
    summary="Update a menu item",
    response_description="The updated menu item.",
    responses={404: MENU_ITEM_NOT_FOUND, 422: INVALID_MENU_ITEM},
)
def update_menu_item(menu_item_id: MenuItemId, body: MenuItemChanges) -> MenuItem:
    """Changes the fields that you send. Other fields stay the same.

    The change applies to all menus that include the menu item.
    """
    return find_menu_item(menu_item_id).model_copy(
        update=body.model_dump(exclude_unset=True)
    )


@router.delete(
    "/{menu_item_id}",
    status_code=204,
    operation_id="deleteMenuItem",
    summary="Delete a menu item",
    response_description="The menu item is deleted.",
    responses={404: MENU_ITEM_NOT_FOUND},
)
def delete_menu_item(menu_item_id: MenuItemId) -> None:
    """Deletes the menu item and removes it from all menus. Existing orders
    don't change.

    To stop selling a menu item for a short time, mark it as unavailable
    instead.
    """
    find_menu_item(menu_item_id)
