"""Orders: what guests buy through the sales channels."""

from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Path, Query
from pydantic import BaseModel, Field
from pydantic.json_schema import SkipJsonSchema

from . import sample_ids as ids
from .errors import INVALID_QUERY, ApiError, error_response
from .pagination import Page, Pagination, get_page
from .sales_channels import SALES_CHANNELS, SalesChannel, SalesChannelType
from .schemas import id_field, nullable

router = APIRouter(prefix="/orders", tags=["Orders"])

OrderId = Annotated[
    UUID, Path(description="Order ID.", examples=[str(ids.DELIVERY_ORDER)])
]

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
    id: UUID = id_field("Order line ID.", ids.DELIVERY_BURGER)
    menu_item_id: UUID = id_field("Menu item ID.", ids.BURGER)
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
        description="Comment for the kitchen.",
        examples=["No pickles"],
        json_schema_extra=nullable,
    )
    status: OrderLineStatus = Field(
        description="Status of the order line in the kitchen.", examples=["pending"]
    )


class OrderSummary(BaseModel):
    id: UUID = id_field("Order ID.", ids.DELIVERY_ORDER)
    number: str = Field(
        description="Order number that guests and staff see.", examples=["A-101"]
    )
    external_id: str | None = Field(
        description="Order ID in the delivery aggregator. `null` for other orders.",
        examples=["BF-58213"],
        json_schema_extra=nullable,
    )
    type: OrderType = Field(
        description="How the guest gets the order.", examples=["delivery"]
    )
    status: OrderStatus = Field(
        description="Order status. Dine-in orders use only `open`, `closed`, and "
        "`canceled`. Other orders use all statuses except `open` and `closed`.",
        examples=["new"],
    )
    location_id: UUID = id_field(
        "Location that received the order.", ids.RIGA_CENTER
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
        json_schema_extra=nullable,
    )
    guest_name: str | None = Field(
        description="First name of the guest. Only delivery aggregators provide it.",
        examples=["Anna"],
        json_schema_extra=nullable,
    )
    guest_phone: str | None = Field(
        description="Phone number of the guest, if the delivery aggregator "
        "provides it.",
        examples=["+371 20000000"],
        json_schema_extra=nullable,
    )
    total: str = Field(
        description="Total price of the order with modifiers.", examples=["21.00"]
    )
    currency: str = Field(
        description="Three-letter currency code (ISO 4217).", examples=["EUR"]
    )


class Order(OrderSummary):
    lines: list[OrderLine] = Field(description="Menu items in the order.")


class StatusChange(BaseModel):
    status: OrderStatus = Field(
        description="Status that the order got.", examples=["accepted"]
    )
    occurred_at: datetime = Field(
        description="Time when the order got the status, in UTC.",
        examples=["2026-12-29T12:11:00Z"],
    )


class OrderHistory(BaseModel):
    items: list[StatusChange] = Field(
        description="Order statuses, the oldest first. The last one is the current "
        "status.",
        examples=[
            [
                {"status": "new", "occurred_at": "2026-12-29T12:10:00Z"},
                {"status": "accepted", "occurred_at": "2026-12-29T12:11:00Z"},
            ]
        ],
    )


class OrderPagination(Pagination):
    total_items: int = Field(
        description="Total number of orders that match the filters.", examples=[4]
    )


class OrderList(BaseModel):
    items: list[OrderSummary] = Field(description="Orders on this page.")
    pagination: OrderPagination


def order_source(sales_channel_id: UUID) -> dict:
    """Return the location and the sales channel of a sample order."""
    for channel in SALES_CHANNELS:
        if channel.id == sales_channel_id:
            return {
                "location_id": channel.location_id,
                "sales_channel": SalesChannel(
                    id=channel.id, type=channel.type, name=channel.name
                ),
            }
    raise ValueError(sales_channel_id)


# The newest orders come first.
ORDERS = [
    Order(
        id=ids.DELIVERY_ORDER,
        number="A-101",
        external_id="BF-58213",
        type="delivery",
        status="new",
        **order_source(ids.RIGA_CENTER_BOLT_FOOD),
        created_at="2026-12-29T12:30:00Z",
        scheduled_for=None,
        guest_name="Anna",
        guest_phone="+371 20000000",
        total="21.00",
        currency="EUR",
        lines=[
            OrderLine(
                id=ids.DELIVERY_BURGER,
                menu_item_id=ids.BURGER,
                quantity=2,
                unit_price="9.50",
                modifiers=[SelectedModifier(name="Extra cheese", price="1.00")],
                comment="No pickles",
                status="pending",
            )
        ],
    ),
    Order(
        id=ids.SCHEDULED_ORDER,
        number="A-100",
        external_id="BF-58190",
        type="pickup",
        status="accepted",
        **order_source(ids.RIGA_CENTER_BOLT_FOOD),
        created_at="2026-12-29T12:10:00Z",
        scheduled_for="2026-12-29T17:00:00Z",
        guest_name="Janis",
        guest_phone=None,
        total="9.50",
        currency="EUR",
        lines=[
            OrderLine(
                id=ids.SCHEDULED_BURGER,
                menu_item_id=ids.BURGER,
                quantity=1,
                unit_price="9.50",
                modifiers=[],
                comment=None,
                status="pending",
            )
        ],
    ),
    Order(
        id=ids.COUNTER_ORDER,
        number="A-099",
        external_id=None,
        type="pickup",
        status="in_preparation",
        **order_source(ids.RIGA_CENTER_COUNTER),
        created_at="2026-12-29T12:05:00Z",
        scheduled_for=None,
        guest_name=None,
        guest_phone=None,
        total="14.50",
        currency="EUR",
        lines=[
            OrderLine(
                id=ids.COUNTER_BURGER,
                menu_item_id=ids.BURGER,
                quantity=1,
                unit_price="8.50",
                modifiers=[],
                comment=None,
                status="cooking",
            ),
            OrderLine(
                id=ids.COUNTER_LEMONADE,
                menu_item_id=ids.LEMONADE,
                quantity=2,
                unit_price="3.00",
                modifiers=[],
                comment=None,
                status="ready",
            ),
        ],
    ),
    Order(
        id=ids.DINE_IN_ORDER,
        number="B-042",
        external_id=None,
        type="dine_in",
        status="open",
        **order_source(ids.OLD_TOWN_DINING_ROOM),
        created_at="2026-12-29T11:50:00Z",
        scheduled_for=None,
        guest_name=None,
        guest_phone=None,
        total="3.00",
        currency="EUR",
        lines=[
            OrderLine(
                id=ids.DINE_IN_LEMONADE,
                menu_item_id=ids.LEMONADE,
                quantity=1,
                unit_price="3.00",
                modifiers=[],
                comment=None,
                status="served",
            )
        ],
    ),
]

HISTORY = {
    ids.DELIVERY_ORDER: [
        StatusChange(status="new", occurred_at="2026-12-29T12:30:00Z"),
    ],
    ids.SCHEDULED_ORDER: [
        StatusChange(status="new", occurred_at="2026-12-29T12:10:00Z"),
        StatusChange(status="accepted", occurred_at="2026-12-29T12:11:00Z"),
    ],
    ids.COUNTER_ORDER: [
        StatusChange(status="accepted", occurred_at="2026-12-29T12:05:00Z"),
        StatusChange(status="in_preparation", occurred_at="2026-12-29T12:05:01Z"),
    ],
    ids.DINE_IN_ORDER: [
        StatusChange(status="open", occurred_at="2026-12-29T11:50:00Z"),
    ],
}

ORDER_NOT_FOUND = error_response(
    "The order doesn't exist in your organization.",
    "order_not_found",
    f"Order {ids.UNKNOWN} doesn't exist.",
)
ORDER_NOT_NEW = error_response(
    "The order isn't `new`: someone has already accepted, rejected, or canceled "
    "it, or it never needed acceptance.",
    "order_not_new",
    f"Order {ids.SCHEDULED_ORDER} has the status accepted. Only new orders can be "
    "accepted or rejected.",
)


def find_order(order_id: UUID) -> Order:
    for order in ORDERS:
        if order.id == order_id:
            return order
    raise ApiError(404, "order_not_found", f"Order {order_id} doesn't exist.")


def find_new_order(order_id: UUID) -> Order:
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
    response_description="List of orders.",
    responses={422: INVALID_QUERY},
)
def list_orders(
    location_id: Annotated[
        UUID | SkipJsonSchema[None],
        Query(
            description="Return only the orders of this location.",
            examples=[str(ids.RIGA_CENTER)],
        ),
    ] = None,
    type: Annotated[
        OrderType | SkipJsonSchema[None],
        Query(description="Return only the orders of this type."),
    ] = None,
    sales_channel_type: Annotated[
        SalesChannelType | SkipJsonSchema[None],
        Query(
            description="Return only the orders from sales channels of this type."
        ),
    ] = None,
    status: Annotated[
        OrderStatus | SkipJsonSchema[None],
        Query(description="Return only the orders with this status."),
    ] = None,
    page: Page = 1,
) -> OrderList:
    """Returns the orders of your organization without their order lines, the
    newest first. To see the order lines, get one order.

    If you use several filters, the list includes only the orders that match all
    of them.
    """
    found = [
        order
        for order in ORDERS
        if location_id in (None, order.location_id)
        and type in (None, order.type)
        and sales_channel_type in (None, order.sales_channel.type)
        and status in (None, order.status)
    ]
    return OrderList(**get_page(found, page))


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


@router.get(
    "/{order_id}/history",
    operation_id="getOrderHistory",
    summary="Get the history of an order",
    response_description="Order statuses with the time of each one.",
    responses={404: ORDER_NOT_FOUND},
)
def get_order_history(order_id: OrderId) -> OrderHistory:
    """Returns all statuses that the order has had and the time when it got each
    of them. The history doesn't include the statuses of order lines."""
    find_order(order_id)
    return OrderHistory(items=HISTORY[order_id])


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
