"""Connections: links between locations and delivery aggregators."""

from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Path, Query
from pydantic import BaseModel, Field, SecretStr
from pydantic.json_schema import SkipJsonSchema

from . import sample_ids as ids
from .errors import INVALID_QUERY, ApiError, error_response
from .locations import find_location
from .menus import find_menu
from .pagination import Page, Pagination, get_page
from .schemas import Changes, id_field

router = APIRouter(prefix="/connections", tags=["Connections"])

ConnectionId = Annotated[
    UUID, Path(description="Connection ID.", examples=[str(ids.ACTIVE_CONNECTION)])
]

LocationId = Annotated[UUID, id_field("Location that you connect.", ids.RIGA_CENTER)]
Provider = Annotated[
    Literal["bolt_food", "wolt"],
    Field(description="Delivery aggregator.", examples=["wolt"]),
]
ExternalId = Annotated[
    str,
    Field(
        min_length=1,
        description="ID of the location's store in the delivery aggregator.",
        examples=["store-7731"],
    ),
]
MenuId = Annotated[
    UUID,
    id_field(
        "Menu that the location sells through the delivery aggregator. "
        "Its currency must match the currency of the location.",
        ids.DELIVERY_MENU,
    ),
]


class Credentials(BaseModel):
    """Credentials that the delivery aggregator gave you. The API never returns
    them."""

    client_id: str = Field(
        min_length=1,
        description="Client ID from the delivery aggregator.",
        examples=["riga-center"],
    )
    client_secret: SecretStr = Field(
        min_length=1,
        description="Client secret from the delivery aggregator.",
        examples=["your-client-secret"],
    )


class NewConnection(BaseModel):
    location_id: LocationId
    provider: Provider
    external_id: ExternalId
    menu_id: MenuId
    credentials: Credentials


class Connection(BaseModel):
    id: UUID = id_field("Connection ID.", ids.ACTIVE_CONNECTION)
    location_id: LocationId
    provider: Provider
    external_id: ExternalId
    menu_id: MenuId
    status: Literal["active", "paused", "error"] = Field(
        description="Connection status:\n\n"
        "- `active`: the location receives orders from the delivery aggregator.\n"
        "- `paused`: you paused the connection, and the location doesn't receive "
        "new orders.\n"
        "- `error`: the delivery aggregator no longer accepts the credentials. "
        "Send new ones to restore the connection.",
        examples=["active"],
    )


class ConnectionChanges(Changes):
    menu_id: MenuId = None
    credentials: Credentials = None
    status: Literal["active", "paused"] = Field(
        default=None,
        description="Send `paused` to pause the connection or `active` to resume it.",
        examples=["paused"],
    )


class ConnectionPagination(Pagination):
    total_items: int = Field(
        description="Total number of connections that match the filter.", examples=[2]
    )


class ConnectionList(BaseModel):
    items: list[Connection] = Field(description="Connections on this page.")
    pagination: ConnectionPagination


CONNECTIONS = [
    Connection(
        id=ids.ACTIVE_CONNECTION,
        location_id=ids.RIGA_CENTER,
        provider="bolt_food",
        external_id="store-4402",
        menu_id=ids.DELIVERY_MENU,
        status="active",
    ),
    Connection(
        id=ids.BROKEN_CONNECTION,
        location_id=ids.OLD_TOWN,
        provider="bolt_food",
        external_id="store-4417",
        menu_id=ids.DELIVERY_MENU,
        status="error",
    ),
]

CONNECTION_NOT_FOUND = error_response(
    "The connection doesn't exist in your organization.",
    "connection_not_found",
    f"Connection {ids.UNKNOWN} doesn't exist.",
)
INVALID_CONNECTION = error_response(
    "The delivery aggregator didn't accept the credentials "
    "(`invalid_credentials`), or a field is invalid (`invalid_request`).",
    "invalid_credentials",
    "The delivery aggregator didn't accept the credentials.",
)


def find_connection(connection_id: UUID) -> Connection:
    for connection in CONNECTIONS:
        if connection.id == connection_id:
            return connection
    raise ApiError(
        404, "connection_not_found", f"Connection {connection_id} doesn't exist."
    )


def check_credentials(credentials: Credentials | None) -> None:
    """The stub accepts any credentials except the secret `wrong`."""
    if credentials is None or credentials.client_secret.get_secret_value() == "wrong":
        raise ApiError(
            422,
            "invalid_credentials",
            "The delivery aggregator didn't accept the credentials.",
        )


@router.get(
    "",
    operation_id="listConnections",
    summary="List connections",
    response_description="List of connections.",
    responses={422: INVALID_QUERY},
)
def list_connections(
    location_id: Annotated[
        UUID | SkipJsonSchema[None],
        Query(
            description="Return only the connections of this location.",
            examples=[str(ids.RIGA_CENTER)],
        ),
    ] = None,
    page: Page = 1,
) -> ConnectionList:
    """Returns the connections of your organization to delivery aggregators."""
    found = [
        connection
        for connection in CONNECTIONS
        if location_id in (None, connection.location_id)
    ]
    return ConnectionList(**get_page(found, page))


@router.post(
    "",
    status_code=201,
    operation_id="createConnection",
    summary="Connect a delivery aggregator",
    response_description="The new connection.",
    responses={
        404: error_response(
            "The location (`location_not_found`) or the menu (`menu_not_found`) "
            "doesn't exist in your organization.",
            "location_not_found",
            f"Location {ids.UNKNOWN} doesn't exist.",
        ),
        409: error_response(
            "The location already has a connection to this delivery aggregator.",
            "connection_exists",
            f"Location {ids.RIGA_CENTER} is already connected to bolt_food.",
        ),
        422: INVALID_CONNECTION,
    },
)
def create_connection(body: NewConnection) -> Connection:
    """Connects a location to a delivery aggregator.

    Before you start, get the store ID and the credentials from the delivery
    aggregator. ServeFlow checks the credentials, creates a sales channel for
    the location, and publishes the menu. The connection is `active` right away.

    Each location needs its own connection.
    """
    find_location(body.location_id)
    find_menu(body.menu_id)
    for connection in CONNECTIONS:
        if (connection.location_id, connection.provider) == (
            body.location_id,
            body.provider,
        ):
            raise ApiError(
                409,
                "connection_exists",
                f"Location {body.location_id} is already connected to "
                f"{body.provider}.",
            )
    check_credentials(body.credentials)
    return Connection(
        id=ids.NEW_CONNECTION, status="active", **body.model_dump(exclude={"credentials"})
    )


@router.get(
    "/{connection_id}",
    operation_id="getConnection",
    summary="Get a connection",
    response_description="The connection.",
    responses={404: CONNECTION_NOT_FOUND},
)
def get_connection(connection_id: ConnectionId) -> Connection:
    """Returns one connection by its ID, without the credentials."""
    return find_connection(connection_id)


@router.patch(
    "/{connection_id}",
    operation_id="updateConnection",
    summary="Update a connection",
    response_description="The updated connection.",
    responses={
        404: error_response(
            "The connection (`connection_not_found`) or the menu "
            "(`menu_not_found`) doesn't exist in your organization.",
            "connection_not_found",
            f"Connection {ids.UNKNOWN} doesn't exist.",
        ),
        422: INVALID_CONNECTION,
    },
)
def update_connection(
    connection_id: ConnectionId, body: ConnectionChanges
) -> Connection:
    """Changes the fields that you send. Other fields stay the same.

    Use this request to:

    - Pause or resume the connection: send `status`.
    - Restore a connection with the status `error`: send new `credentials`. The
      connection becomes `active`.
    - Sell another menu: send `menu_id`.
    """
    connection = find_connection(connection_id)
    changes = body.model_dump(exclude_unset=True, exclude={"credentials"})
    if body.menu_id:
        find_menu(body.menu_id)
    if body.credentials:
        check_credentials(body.credentials)
        if connection.status == "error":
            changes.setdefault("status", "active")
    elif connection.status == "error" and body.status == "active":
        check_credentials(None)
    return connection.model_copy(update=changes)


@router.delete(
    "/{connection_id}",
    status_code=204,
    operation_id="deleteConnection",
    summary="Disconnect a delivery aggregator",
    response_description="The connection is deleted.",
    responses={404: CONNECTION_NOT_FOUND},
)
def delete_connection(connection_id: ConnectionId) -> None:
    """Deletes the connection and its credentials. The location no longer
    receives orders from the delivery aggregator. Existing orders stay in
    ServeFlow.

    To stop orders for a short time, pause the connection instead.
    """
    find_connection(connection_id)
