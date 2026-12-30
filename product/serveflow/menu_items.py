"""Menu items: dishes, drinks, and combos that the organization sells."""

from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Path, Query
from pydantic import BaseModel, Field
from pydantic.json_schema import SkipJsonSchema

from . import sample_ids as ids
from .errors import INVALID_QUERY, ApiError, error_response
from .pagination import Page, Pagination, get_page
from .schemas import Changes, id_field, nullable

router = APIRouter(prefix="/menu-items", tags=["Menu items"])

MenuItemId = Annotated[
    UUID, Path(description="Menu item ID.", examples=[str(ids.BURGER)])
]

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
ImageSource = Annotated[
    str,
    Field(
        pattern=r"^https://.+",
        description="Public HTTPS address of the photo: JPEG or PNG, up to 10 MB. "
        "ServeFlow downloads the photo and stores its own copy.",
        examples=["https://example.com/photos/burger.jpg"],
    ),
]
MenuItemStatus = Literal["active", "inactive"]


class NewMenuItem(BaseModel):
    name: Name
    description: Description = ""
    category: Category
    allergens: Allergens = []
    preparation_time: PreparationTime
    image_url: ImageSource | SkipJsonSchema[None] = Field(
        default=None, json_schema_extra=lambda schema: schema.pop("default", None)
    )


class MenuItem(BaseModel):
    id: UUID = id_field("Menu item ID.", ids.BURGER)
    name: Name
    description: Description
    category: Category
    allergens: Allergens
    preparation_time: PreparationTime
    image_url: str | None = Field(
        description="Address of the photo in ServeFlow. `null` if there is no photo.",
        examples=[f"https://images.serveflow.example/{ids.BURGER}.jpg"],
        json_schema_extra=nullable,
    )
    status: MenuItemStatus = Field(
        description="Guests can order only `active` menu items.", examples=["active"]
    )


class MenuItemChanges(Changes):
    name: Name = None
    description: Description = None
    category: Category = None
    allergens: Allergens = None
    preparation_time: PreparationTime = None
    image_url: ImageSource = None
    status: MenuItemStatus = Field(
        default=None,
        description="Send `inactive` to deactivate the menu item or `active` to "
        "activate it.",
        examples=["inactive"],
    )


class MenuItemPagination(Pagination):
    total_items: int = Field(description="Total number of menu items.", examples=[4])


class MenuItemList(BaseModel):
    items: list[MenuItem] = Field(description="Menu items on this page.")
    pagination: MenuItemPagination


def image_address(menu_item_id: UUID) -> str:
    return f"https://images.serveflow.example/{menu_item_id}.jpg"


MENU_ITEMS = [
    MenuItem(
        id=ids.BURGER,
        name="Classic burger",
        description="Beef patty, cheddar, pickles, and house sauce.",
        category="Burgers",
        allergens=["gluten", "milk"],
        preparation_time=15,
        image_url=image_address(ids.BURGER),
        status="active",
    ),
    MenuItem(
        id=ids.LEMONADE,
        name="Lemonade",
        description="Homemade lemonade with mint.",
        category="Drinks",
        allergens=[],
        preparation_time=3,
        image_url=None,
        status="active",
    ),
    # This menu item isn't in any menu.
    MenuItem(
        id=ids.TIRAMISU,
        name="Tiramisu",
        description="Classic tiramisu with espresso.",
        category="Desserts",
        allergens=["eggs", "gluten", "milk"],
        preparation_time=5,
        image_url=None,
        status="active",
    ),
    # The restaurant menu includes this menu item, but guests can't order it.
    MenuItem(
        id=ids.PUMPKIN_SOUP,
        name="Pumpkin soup",
        description="Cream soup with roasted pumpkin seeds.",
        category="Soups",
        allergens=["milk"],
        preparation_time=10,
        image_url=None,
        status="inactive",
    ),
]

MENU_ITEM_NOT_FOUND = error_response(
    "The menu item doesn't exist in your organization.",
    "menu_item_not_found",
    f"Menu item {ids.UNKNOWN} doesn't exist.",
)
INVALID_MENU_ITEM = error_response(
    "A field is invalid (`invalid_request`), or ServeFlow can't download the photo "
    "(`invalid_image`).",
    "invalid_image",
    "ServeFlow can't download the photo from image_url.",
)


def find_menu_item(menu_item_id: UUID) -> MenuItem:
    for menu_item in MENU_ITEMS:
        if menu_item.id == menu_item_id:
            return menu_item
    raise ApiError(
        404, "menu_item_not_found", f"Menu item {menu_item_id} doesn't exist."
    )


def save_image(image_url: str | None, menu_item_id: UUID) -> str | None:
    """The stub doesn't download photos. It rejects only addresses with `wrong`."""
    if image_url is None:
        return None
    if "wrong" in image_url:
        raise ApiError(
            422, "invalid_image", "ServeFlow can't download the photo from image_url."
        )
    return image_address(menu_item_id)


@router.get(
    "",
    operation_id="listMenuItems",
    summary="List menu items",
    response_description="List of menu items.",
    responses={422: INVALID_QUERY},
)
def list_menu_items(
    category: Annotated[
        str | SkipJsonSchema[None],
        Query(
            description="Return only the menu items of this category.",
            examples=["Burgers"],
        ),
    ] = None,
    status: Annotated[
        MenuItemStatus | SkipJsonSchema[None],
        Query(description="Return only the menu items with this status."),
    ] = None,
    page: Page = 1,
) -> MenuItemList:
    """Returns all menu items of your organization, including `inactive` ones
    and those that aren't in any menu.

    To find the menu items that you can activate again, set `status` to
    `inactive`.
    """
    found = [
        item
        for item in MENU_ITEMS
        if category in (None, item.category) and status in (None, item.status)
    ]
    return MenuItemList(**get_page(found, page))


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
    fields = body.model_dump()
    fields["image_url"] = save_image(body.image_url, ids.NEW_MENU_ITEM)
    return MenuItem(id=ids.NEW_MENU_ITEM, status="active", **fields)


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
    """Changes the fields that you send. Other fields stay the same. The change
    applies to all menus that include the menu item.

    To stop selling a menu item for good, deactivate it: send `status` with the
    value `inactive`. Guests can no longer order it in any location, and **Get a
    menu** no longer returns it. Existing orders don't change.

    You can activate the menu item again at any time: send `active`. It returns
    to the same menus with the same prices. To find its ID, list the menu items
    with the `inactive` status.

    To stop selling a menu item for a short time in one location, mark it as
    unavailable instead.
    """
    menu_item = find_menu_item(menu_item_id)
    changes = body.model_dump(exclude_unset=True)
    if body.image_url:
        changes["image_url"] = save_image(body.image_url, menu_item_id)
    return menu_item.model_copy(update=changes)
