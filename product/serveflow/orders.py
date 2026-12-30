"""Orders: what guests buy through the sales channels."""

from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Path, Query
from pydantic import BaseModel, Field

from .errors import INVALID_REQUEST, ApiError, error_response
from .menus import SalesChannel
from .pagination import Limit, Offset

router = APIRouter(prefix="/orders", tags=["Orders"])

OrderId = Annotated[str, Path(description="Order ID.", examples=["ord_001"])]

OrderStatus = Literal[
    "new",
    "accepted",
    "in_preparation",
    "ready",
    "completed",
    "rejected",
    "open",
    "closed",
    "canceled",
]
OrderLineStatus = Literal["pending", "cooking", "ready", "served", "canceled"]
OrderType = Literal["dine_in", "pickup", "delivery"]


class SelectedModifier(BaseModel):
    name: str = Field(description="Modifier name.", examples=["Extra cheese"])
    price: str = Field(description="Price of the modifier.", examples=["1.00"])


class OrderLine(BaseModel):
    id: str = Field(description="Order line ID.", examples=["line_001"])
    menu_item_id: str = Field(description="Menu item ID.", examples=["item_001"])
    quantity: int = Field(description="Number of menu items.", examples=[2])
    unit_price: str = Field(
        description="Price of one menu item without modifiers, copied from the "
        "menu when the guest placed the order.",
        examples=["9.50"],
    )
    modifiers: list[SelectedModifier] = Field(
        description="Modifiers that the guest selected."
    )
    comment: str | None = Field(
        description="Comment for the kitchen.", examples=["No pickles"]
    )
    status: OrderLineStatus = Field(
        description="Status of the order line in the kitchen.", examples=["pending"]
    )


class OrderSummary(BaseModel):
    id: str = Field(description="Order ID.", examples=["ord_001"])
    number: str = Field(
        description="Order number that guests and staff see.", examples=["A-101"]
    )
    external_id: str | None = Field(
        description="Order ID in the delivery aggregator. `null` for other orders.",
        examples=["BF-58213"],
    )
    type: OrderType = Field(
        description="How the guest gets the order.", examples=["delivery"]
    )
    status: OrderStatus = Field(
        description="Order status. Dine-in orders use only `open`, `closed`, and "
        "`canceled`. Other orders use all statuses except `open` and `closed`.",
        examples=["new"],
    )
    sales_channel: SalesChannel = Field(
        description="Sales channel that the order comes from."
    )
    created_at: datetime = Field(
        description="Time when ServeFlow received the order, in UTC.",
        examples=["2026-12-29T12:30:00Z"],
    )
    scheduled_for: datetime | None = Field(
        description="Time when the guest wants to get the order, in UTC. `null` "
        "means as soon as possible.",
        examples=["2026-12-29T17:00:00Z"],
    )
    guest_name: str | None = Field(
        description="First name of the guest. Only delivery aggregators provide it.",
        examples=["Anna"],
    )
    guest_phone: str | None = Field(
        description="Phone number of the guest, if the delivery aggregator "
        "provides it.",
        examples=["+371 20000000"],
    )
    total: str = Field(
        description="Total price of the order with modifiers.", examples=["21.00"]
    )
    currency: str = Field(
        description="Three-letter currency code (ISO 4217).", examples=["EUR"]
    )


class Order(OrderSummary):
    lines: list[OrderLine] = Field(description="Menu items in the order.")


class OrderList(BaseModel):
    items: list[OrderSummary] = Field(description="Orders on this page.")
    total: int = Field(
        description="Number of orders on all pages that match the filters.",
        examples=[4],
    )


BOLT_FOOD = SalesChannel(location_id="loc_001", type="aggregator", name="Bolt Food")

# The newest orders come first.
ORDERS = [
    Order(
        id="ord_001",
        number="A-101",
        external_id="BF-58213",
        type="delivery",
        status="new",
        sales_channel=BOLT_FOOD,
        created_at="2026-12-29T12:30:00Z",
        scheduled_for=None,
        guest_name="Anna",
        guest_phone="+371 20000000",
        total="21.00",
        currency="EUR",
        lines=[
            OrderLine(
                id="line_001",
                menu_item_id="item_001",
                quantity=2,
                unit_price="9.50",
                modifiers=[SelectedModifier(name="Extra cheese", price="1.00")],
                comment="No pickles",
                status="pending",
            )
        ],
    ),
    Order(
        id="ord_002",
        number="A-100",
        external_id="BF-58190",
        type="pickup",
        status="accepted",
        sales_channel=BOLT_FOOD,
        created_at="2026-12-29T12:10:00Z",
        scheduled_for="2026-12-29T17:00:00Z",
        guest_name="Janis",
        guest_phone=None,
        total="9.50",
        currency="EUR",
        lines=[
            OrderLine(
                id="line_002",
                menu_item_id="item_001",
                quantity=1,
                unit_price="9.50",
                modifiers=[],
                comment=None,
                status="pending",
            )
        ],
    ),
    Order(
        id="ord_003",
        number="A-099",
        external_id=None,
        type="pickup",
        status="in_preparation",
        sales_channel=SalesChannel(
            location_id="loc_001", type="counter", name="Counter"
        ),
        created_at="2026-12-29T12:05:00Z",
        scheduled_for=None,
        guest_name=None,
        guest_phone=None,
        total="14.50",
        currency="EUR",
        lines=[
            OrderLine(
                id="line_003",
                menu_item_id="item_001",
                quantity=1,
                unit_price="8.50",
                modifiers=[],
                comment=None,
                status="cooking",
            ),
            OrderLine(
                id="line_004",
                menu_item_id="item_002",
                quantity=2,
                unit_price="3.00",
                modifiers=[],
                comment=None,
                status="ready",
            ),
        ],
    ),
    Order(
        id="ord_004",
        number="B-042",
        external_id=None,
        type="dine_in",
        status="open",
        sales_channel=SalesChannel(
            location_id="loc_002", type="dining_room", name="Dining room"
        ),
        created_at="2026-12-29T11:50:00Z",
        scheduled_for=None,
        guest_name=None,
        guest_phone=None,
        total="3.00",
        currency="EUR",
        lines=[
            OrderLine(
                id="line_005",
                menu_item_id="item_002",
                quantity=1,
                unit_price="3.00",
                modifiers=[],
                comment=None,
                status="served",
            )
        ],
    ),
]

ORDER_NOT_FOUND = error_response(
    "The order doesn't exist in your organization.",
    "order_not_found",
    "Order ord_999 doesn't exist.",
)
ORDER_NOT_NEW = error_response(
    "The order isn't `new`: someone has already accepted, rejected, or canceled "
    "it, or it never needed acceptance.",
    "order_not_new",
    "Order ord_002 has the status accepted. Only new orders can be accepted or "
    "rejected.",
)


def find_order(order_id: str) -> Order:
    for order in ORDERS:
        if order.id == order_id:
            return order
    raise ApiError(404, "order_not_found", f"Order {order_id} doesn't exist.")


def find_new_order(order_id: str) -> Order:
    order = find_order(order_id)
    if order.status != "new":
        raise ApiError(
            409,
            "order_not_new",
            f"Order {order_id} has the status {order.status}. Only new orders can "
            "be accepted or rejected.",
        )
    return order


@router.get(
    "",
    operation_id="listOrders",
    summary="List orders",
    response_description="A page of orders.",
    responses={422: INVALID_REQUEST},
)
def list_orders(
    location_id: Annotated[
        str | None,
        Query(
            description="Return only the orders of this location.",
            examples=["loc_001"],
        ),
    ] = None,
    status: Annotated[
        OrderStatus | None,
        Query(description="Return only the orders with this status."),
    ] = None,
    limit: Limit = 20,
    offset: Offset = 0,
) -> OrderList:
    """Returns the orders of your organization without their order lines, the
    newest first. To see the order lines, get one order."""
    found = [
        order
        for order in ORDERS
        if location_id in (None, order.sales_channel.location_id)
        and status in (None, order.status)
    ]
    page = [
        OrderSummary(**order.model_dump(exclude={"lines"}))
        for order in found[offset : offset + limit]
    ]
    return OrderList(items=page, total=len(found))


@router.get(
    "/{order_id}",
    operation_id="getOrder",
    summary="Get an order",
    response_description="The order.",
    responses={404: ORDER_NOT_FOUND},
)
def get_order(order_id: OrderId) -> Order:
    """Returns one order with its order lines."""
    return find_order(order_id)


@router.post(
    "/{order_id}/accept",
    operation_id="acceptOrder",
    summary="Accept an order",
    response_description="The accepted order.",
    responses={404: ORDER_NOT_FOUND, 409: ORDER_NOT_NEW},
)
def accept_order(order_id: OrderId) -> Order:
    """Accepts a `new` order from a delivery aggregator. ServeFlow reports it to
    the aggregator and sends the order to the kitchen. A scheduled order waits
    until it's time to prepare it.

    The location can't cancel an order after acceptance.
    """
    return find_new_order(order_id).model_copy(update={"status": "accepted"})


@router.post(
    "/{order_id}/reject",
    operation_id="rejectOrder",
    summary="Reject an order",
    response_description="The rejected order.",
    responses={404: ORDER_NOT_FOUND, 409: ORDER_NOT_NEW},
)
def reject_order(order_id: OrderId) -> Order:
    """Rejects a `new` order from a delivery aggregator, for example when the
    kitchen can't prepare it. All order lines become `canceled`.

    You can't undo this action.
    """
    order = find_new_order(order_id)
    lines = [line.model_copy(update={"status": "canceled"}) for line in order.lines]
    return order.model_copy(update={"status": "rejected", "lines": lines})
