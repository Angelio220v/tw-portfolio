"""Webhooks: events that ServeFlow sends, and subscriptions to them."""

from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Header, Path, Response
from pydantic import BaseModel, Field

from . import sample_ids as ids
from .errors import INVALID_QUERY, ApiError, error_response, invalid_request
from .orders import OrderLineStatus, OrderStatus, OrderType
from .pagination import Page, Pagination, get_page
from .schemas import Changes, id_field

# Events

PaymentStatus = Literal["pending", "succeeded", "failed"]


class OrderData(BaseModel):
    id: UUID = id_field("Order ID.", ids.DELIVERY_ORDER)
    number: str = Field(
        description="Order number that guests and staff see.", examples=["A-101"]
    )
    location_id: UUID = id_field(
        "Location that received the order.", ids.RIGA_CENTER
    )
    type: OrderType = Field(
        description="How the guest gets the order.", examples=["delivery"]
    )
    status: OrderStatus = Field(description="Order status.", examples=["accepted"])


class OrderLineData(BaseModel):
    id: UUID = id_field("Order line ID.", ids.DELIVERY_BURGER)
    order_id: UUID = id_field("Order ID.", ids.DELIVERY_ORDER)
    menu_item_id: UUID = id_field("Menu item ID.", ids.BURGER)
    quantity: int = Field(description="Number of menu items.", examples=[2])
    status: OrderLineStatus = Field(
        description="Order line status.", examples=["cooking"]
    )


class PaymentData(BaseModel):
    id: UUID = id_field("Payment ID.", ids.PAYMENT)
    order_id: UUID = id_field("Order ID.", ids.COUNTER_ORDER)
    method: Literal["card", "apple_pay", "google_pay"] = Field(
        description="Payment method.", examples=["card"]
    )
    amount: str = Field(description="Payment amount.", examples=["14.50"])
    currency: str = Field(
        description="Three-letter currency code (ISO 4217).", examples=["EUR"]
    )
    status: PaymentStatus = Field(
        description="Payment status.", examples=["succeeded"]
    )


class RefundData(BaseModel):
    id: UUID = id_field("Refund ID.", ids.REFUND)
    payment_id: UUID = id_field(
        "Payment that the refund belongs to.", ids.PAYMENT
    )
    order_id: UUID = id_field("Order ID.", ids.COUNTER_ORDER)
    amount: str = Field(description="Refund amount.", examples=["3.00"])
    currency: str = Field(
        description="Three-letter currency code (ISO 4217).", examples=["EUR"]
    )
    reason: str = Field(
        description="Reason for the refund.", examples=["Wrong drink"]
    )
    status: PaymentStatus = Field(description="Refund status.", examples=["pending"])


EventType = Annotated[
    Literal["created", "status_changed"],
    Field(description="What happened to the entity.", examples=["status_changed"]),
]


class Event(BaseModel):
    """The part that is the same in all events."""

    id: UUID = id_field(
        "Event ID. It stays the same when ServeFlow sends the event again.",
        ids.EVENT,
    )
    occurred_at: datetime = Field(
        description="Time when the event happened, in UTC.",
        examples=["2026-12-29T12:31:00Z"],
    )


class OrderEvent(Event):
    entity: Literal["order"] = Field(description="Entity that changed.")
    event: EventType
    data: OrderData = Field(description="The order after the event.")


class OrderLineEvent(Event):
    entity: Literal["order_line"] = Field(description="Entity that changed.")
    event: EventType
    data: OrderLineData = Field(description="The order line after the event.")


class PaymentEvent(Event):
    entity: Literal["payment"] = Field(description="Entity that changed.")
    event: EventType
    data: PaymentData = Field(description="The payment after the event.")


class RefundEvent(Event):
    entity: Literal["refund"] = Field(description="Entity that changed.")
    event: EventType
    data: RefundData = Field(description="The refund after the event.")


AnyEvent = Annotated[
    OrderEvent | OrderLineEvent | PaymentEvent | RefundEvent,
    Field(discriminator="entity"),
]

events = APIRouter(tags=["Webhooks"])


@events.post(
    "event",
    status_code=200,
    response_class=Response,
    operation_id="receiveEvent",
    summary="Receive an event",
    response_description="Your server received the event. ServeFlow ignores the "
    "response body.",
    responses={
        "default": {
            "description": "Your server didn't process the event. ServeFlow sends it "
            "again later."
        }
    },
)
def receive_event(
    body: AnyEvent,
    serveflow_signature: Annotated[
        str,
        Header(
            alias="ServeFlow-Signature",
            description="HMAC-SHA256 of the raw request body in hexadecimal format. "
            "The key is the secret of your subscription."
        ),
    ],
) -> None:
    """ServeFlow sends this request to the URL of your subscription. All events
    have the same format: only `data` depends on the entity.

    - **Check the signature.** Calculate the signature of the request body and
      compare it with the `ServeFlow-Signature` header. If they differ, ignore
      the event.
    - **Respond quickly.** Return any `2xx` status within 10 seconds. Otherwise,
      ServeFlow sends the event again, with growing intervals, for 24 hours.
    - **Skip duplicates.** The same event can arrive more than once. Save the
      `id` of each event that you process, and skip events with a known `id`.
    - **Don't rely on the order of events.** An older event can arrive after a
      newer one. Compare `occurred_at`.

    Orders from the counter and kiosks appear after the guest pays. Their
    payments have the status `succeeded` in the `created` event.
    """


# Subscriptions

router = APIRouter(prefix="/webhook-subscriptions", tags=["Webhooks"])

SubscriptionId = Annotated[
    UUID, Path(description="Subscription ID.", examples=[str(ids.SUBSCRIPTION)])
]
Url = Annotated[
    str,
    Field(
        pattern=r"^https://.+",
        description="HTTPS address of your server that receives events.",
        examples=["https://example.com/serveflow-events"],
    ),
]
Entities = Annotated[
    list[Literal["order", "order_line", "payment", "refund"]],
    Field(
        min_length=1,
        description="Entities whose events you want to receive.",
        examples=[["order", "payment"]],
    ),
]
Events = Annotated[
    list[Literal["created", "status_changed"]],
    Field(
        min_length=1,
        description="Events that you want to receive for each of these entities.",
        examples=[["status_changed"]],
    ),
]
SubscriptionStatus = Literal["active", "disabled"]


class NewSubscription(BaseModel):
    url: Url
    entities: Entities
    events: Events


class Subscription(BaseModel):
    id: UUID = id_field("Subscription ID.", ids.SUBSCRIPTION)
    url: Url
    entities: Entities
    events: Events
    status: SubscriptionStatus = Field(
        description="ServeFlow sends events only to `active` subscriptions.",
        examples=["active"],
    )


class CreatedSubscription(Subscription):
    secret: str = Field(
        description="Secret for checking event signatures. The API returns it only "
        "once, so save it now.",
        examples=["your-webhook-secret"],
    )


class SubscriptionChanges(Changes):
    url: Url = None
    entities: Entities = None
    events: Events = None
    status: SubscriptionStatus = Field(
        default=None,
        description="Send `disabled` to stop events or `active` to resume them.",
        examples=["disabled"],
    )


class SubscriptionPagination(Pagination):
    total_items: int = Field(
        description="Total number of subscriptions.", examples=[1]
    )


class SubscriptionList(BaseModel):
    items: list[Subscription] = Field(description="Subscriptions on this page.")
    pagination: SubscriptionPagination


SUBSCRIPTIONS = [
    Subscription(
        id=ids.SUBSCRIPTION,
        url="https://example.com/serveflow-events",
        entities=["order", "payment"],
        events=["status_changed"],
        status="active",
    )
]

SUBSCRIPTION_NOT_FOUND = error_response(
    "The subscription doesn't exist in your organization.",
    "subscription_not_found",
    f"Subscription {ids.UNKNOWN} doesn't exist.",
)
INVALID_SUBSCRIPTION = invalid_request(
    "entities: List should have at least 1 item after validation, not 0"
)


def find_subscription(subscription_id: UUID) -> Subscription:
    for subscription in SUBSCRIPTIONS:
        if subscription.id == subscription_id:
            return subscription
    raise ApiError(
        404,
        "subscription_not_found",
        f"Subscription {subscription_id} doesn't exist.",
    )


@router.get(
    "",
    operation_id="listSubscriptions",
    summary="List subscriptions",
    response_description="List of subscriptions.",
    responses={422: INVALID_QUERY},
)
def list_subscriptions(page: Page = 1) -> SubscriptionList:
    """Returns the webhook subscriptions of your organization."""
    return SubscriptionList(**get_page(SUBSCRIPTIONS, page))


@router.post(
    "",
    status_code=201,
    operation_id="createSubscription",
    summary="Subscribe to events",
    response_description="The new subscription with its secret.",
    responses={422: INVALID_SUBSCRIPTION},
)
def create_subscription(body: NewSubscription) -> CreatedSubscription:
    """Creates a subscription. ServeFlow starts to send events from all your
    locations right away.

    ServeFlow sends every event from `events` for every entity from `entities`. To
    receive different events for different entities, create several subscriptions.

    Save the `secret` from the response: you need it to check event signatures.
    """
    return CreatedSubscription(
        id=ids.NEW_SUBSCRIPTION,
        status="active",
        secret="your-webhook-secret",
        **body.model_dump(),
    )


@router.get(
    "/{subscription_id}",
    operation_id="getSubscription",
    summary="Get a subscription",
    response_description="The subscription.",
    responses={404: SUBSCRIPTION_NOT_FOUND},
)
def get_subscription(subscription_id: SubscriptionId) -> Subscription:
    """Returns one subscription by its ID, without the secret."""
    return find_subscription(subscription_id)


@router.patch(
    "/{subscription_id}",
    operation_id="updateSubscription",
    summary="Update a subscription",
    response_description="The updated subscription.",
    responses={404: SUBSCRIPTION_NOT_FOUND, 422: INVALID_SUBSCRIPTION},
)
def update_subscription(
    subscription_id: SubscriptionId, body: SubscriptionChanges
) -> Subscription:
    """Changes the fields that you send. Other fields and the secret stay the
    same."""
    return find_subscription(subscription_id).model_copy(
        update=body.model_dump(exclude_unset=True)
    )


@router.delete(
    "/{subscription_id}",
    status_code=204,
    operation_id="deleteSubscription",
    summary="Delete a subscription",
    response_description="The subscription is deleted.",
    responses={404: SUBSCRIPTION_NOT_FOUND},
)
def delete_subscription(subscription_id: SubscriptionId) -> None:
    """Deletes the subscription. ServeFlow stops sending events to its URL."""
    find_subscription(subscription_id)
