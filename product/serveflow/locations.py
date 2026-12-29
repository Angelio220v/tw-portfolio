"""Locations: places that sell and prepare food."""

from typing import Annotated

from fastapi import APIRouter, Path, Query
from pydantic import BaseModel, Field

from .errors import INVALID_REQUEST, ApiError, error_response

router = APIRouter(prefix="/locations", tags=["Locations"])


class Location(BaseModel):
    id: str = Field(description="Location ID.", examples=["loc_001"])
    name: str = Field(description="Location name.", examples=["Riga Center"])
    address: str = Field(
        description="Street address.", examples=["Brivibas iela 21"]
    )
    locality: str = Field(description="City, town, or village.", examples=["Riga"])
    country: str = Field(
        description="Two-letter country code (ISO 3166-1).", examples=["LV"]
    )
    time_zone: str = Field(
        description="Time zone from the IANA database.", examples=["Europe/Riga"]
    )
    currency: str = Field(
        description="Three-letter currency code (ISO 4217). "
        "All prices and orders of the location use it.",
        examples=["EUR"],
    )
    latitude: float = Field(description="Latitude in degrees.", examples=[56.9539])
    longitude: float = Field(description="Longitude in degrees.", examples=[24.1206])
    languages: list[str] = Field(
        description="Language codes (ISO 639-1) that the location uses.",
        examples=[["lv", "en"]],
    )


class LocationList(BaseModel):
    items: list[Location] = Field(description="Locations on this page.")
    total: int = Field(
        description="Number of locations on all pages.", examples=[2]
    )


LOCATIONS = [
    Location(
        id="loc_001",
        name="Riga Center",
        address="Brivibas iela 21",
        locality="Riga",
        country="LV",
        time_zone="Europe/Riga",
        currency="EUR",
        latitude=56.9539,
        longitude=24.1206,
        languages=["lv", "en"],
    ),
    Location(
        id="loc_002",
        name="Old Town",
        address="Kalku iela 8",
        locality="Riga",
        country="LV",
        time_zone="Europe/Riga",
        currency="EUR",
        latitude=56.9483,
        longitude=24.1083,
        languages=["lv", "en"],
    ),
]


@router.get(
    "",
    operation_id="listLocations",
    summary="List locations",
    response_description="A page of locations.",
    responses={422: INVALID_REQUEST},
)
def list_locations(
    limit: Annotated[
        int, Query(ge=1, le=100, description="Maximum number of locations to return.")
    ] = 20,
    offset: Annotated[
        int, Query(ge=0, description="Number of locations to skip.")
    ] = 0,
) -> LocationList:
    """Returns the locations of your organization.

    Use a location ID from this list in other requests, for example to get
    the orders of one location.
    """
    return LocationList(
        items=LOCATIONS[offset : offset + limit], total=len(LOCATIONS)
    )


@router.get(
    "/{location_id}",
    operation_id="getLocation",
    summary="Get a location",
    response_description="The location.",
    responses={
        404: error_response(
            "The location doesn't exist in your organization.",
            "location_not_found",
            "Location loc_999 doesn't exist.",
        ),
    },
)
def get_location(
    location_id: Annotated[
        str, Path(description="Location ID.", examples=["loc_001"])
    ],
) -> Location:
    """Returns one location by its ID."""
    for location in LOCATIONS:
        if location.id == location_id:
            return location
    raise ApiError(
        404, "location_not_found", f"Location {location_id} doesn't exist."
    )
