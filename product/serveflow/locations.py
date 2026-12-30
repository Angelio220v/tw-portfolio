"""Locations: places that sell and prepare food."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Path
from pydantic import BaseModel, Field

from . import sample_ids as ids
from .errors import INVALID_QUERY, ApiError, error_response
from .pagination import Page, Pagination, get_page
from .sales_channels import SALES_CHANNELS, SalesChannel
from .schemas import id_field

router = APIRouter(prefix="/locations", tags=["Locations"])

LocationId = Annotated[
    UUID, Path(description="Location ID.", examples=[str(ids.RIGA_CENTER)])
]


class MenuReference(BaseModel):
    id: UUID = id_field("Menu ID.", ids.DELIVERY_MENU)
    name: str = Field(description="Menu name.", examples=["Delivery menu"])


class LocationSalesChannel(SalesChannel):
    menu: MenuReference = Field(description="Menu that the sales channel uses.")


class LocationSummary(BaseModel):
    id: UUID = id_field("Location ID.", ids.RIGA_CENTER)
    name: str = Field(description="Location name.", examples=["Riga Center"])
    country: str = Field(
        description="Two-letter country code (ISO 3166-1).", examples=["LV"]
    )
    region: str = Field(description="Region of the country.", examples=["Vidzeme"])
    locality: str = Field(description="City, town, or village.", examples=["Riga"])
    address: str = Field(
        description="Address within the locality: street, building number, and "
        "postal code.",
        examples=["Brivibas iela 21, LV-1010"],
    )
    latitude: float = Field(description="Latitude in degrees.", examples=[56.9539])
    longitude: float = Field(description="Longitude in degrees.", examples=[24.1206])
    time_zone: str = Field(
        description="Time zone from the IANA database.", examples=["Europe/Riga"]
    )
    currency: str = Field(
        description="Three-letter currency code (ISO 4217). "
        "All prices and orders of the location use it.",
        examples=["EUR"],
    )
    languages: list[str] = Field(
        description="Language codes (ISO 639-1) that the location uses.",
        examples=[["lv", "en"]],
    )


class Location(LocationSummary):
    sales_channels: list[LocationSalesChannel] = Field(
        description="Sales channels of the location with their menus."
    )


class LocationPagination(Pagination):
    total_items: int = Field(description="Total number of locations.", examples=[2])


class LocationList(BaseModel):
    items: list[LocationSummary] = Field(description="Locations on this page.")
    pagination: LocationPagination


LOCATIONS = [
    LocationSummary(
        id=ids.RIGA_CENTER,
        name="Riga Center",
        country="LV",
        region="Vidzeme",
        locality="Riga",
        address="Brivibas iela 21, LV-1010",
        latitude=56.9539,
        longitude=24.1206,
        time_zone="Europe/Riga",
        currency="EUR",
        languages=["lv", "en"],
    ),
    LocationSummary(
        id=ids.OLD_TOWN,
        name="Old Town",
        country="LV",
        region="Vidzeme",
        locality="Riga",
        address="Kalku iela 8, LV-1050",
        latitude=56.9483,
        longitude=24.1083,
        time_zone="Europe/Riga",
        currency="EUR",
        languages=["lv", "en"],
    ),
]

LOCATION_NOT_FOUND = error_response(
    "The location doesn't exist in your organization.",
    "location_not_found",
    f"Location {ids.UNKNOWN} doesn't exist.",
)


def find_location(location_id: UUID) -> LocationSummary:
    for location in LOCATIONS:
        if location.id == location_id:
            return location
    raise ApiError(
        404, "location_not_found", f"Location {location_id} doesn't exist."
    )


@router.get(
    "",
    operation_id="listLocations",
    summary="List locations",
    response_description="List of locations.",
    responses={422: INVALID_QUERY},
)
def list_locations(page: Page = 1) -> LocationList:
    """Returns the locations of your organization without their sales channels.
    To see the sales channels, get one location.

    Use a location ID from this list in other requests, for example to get
    the orders of one location.
    """
    return LocationList(**get_page(LOCATIONS, page))


@router.get(
    "/{location_id}",
    operation_id="getLocation",
    summary="Get a location",
    response_description="The location.",
    responses={404: LOCATION_NOT_FOUND},
)
def get_location(location_id: LocationId) -> Location:
    """Returns one location with its sales channels and the menu of each sales
    channel."""
    location = find_location(location_id)
    sales_channels = [
        LocationSalesChannel(
            id=channel.id,
            type=channel.type,
            name=channel.name,
            menu=MenuReference(id=channel.menu_id, name=channel.menu_name),
        )
        for channel in SALES_CHANNELS
        if channel.location_id == location_id
    ]
    return Location(**location.model_dump(), sales_channels=sales_channels)
