"""Sales channels: how locations sell. Locations, menus, and orders show them."""

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

from . import sample_ids as ids
from .schemas import id_field

SalesChannelType = Literal["dining_room", "counter", "kiosk", "aggregator"]


class SalesChannel(BaseModel):
    id: UUID = id_field("Sales channel ID.", ids.RIGA_CENTER_BOLT_FOOD)
    type: SalesChannelType = Field(
        description="Type of the sales channel.", examples=["aggregator"]
    )
    name: str = Field(
        description="Name of the sales channel.", examples=["Bolt Food"]
    )


class SalesChannelRecord(SalesChannel):
    """Sample data. The API doesn't return it in this form."""

    location_id: UUID
    menu_id: UUID
    menu_name: str


def _record(id: UUID, type: str, name: str, location_id: UUID) -> SalesChannelRecord:
    delivery = type == "aggregator"
    return SalesChannelRecord(
        id=id,
        type=type,
        name=name,
        location_id=location_id,
        menu_id=ids.DELIVERY_MENU if delivery else ids.RESTAURANT_MENU,
        menu_name="Delivery menu" if delivery else "Restaurant menu",
    )


SALES_CHANNELS = [
    _record(
        ids.RIGA_CENTER_DINING_ROOM, "dining_room", "Dining room", ids.RIGA_CENTER
    ),
    _record(ids.RIGA_CENTER_COUNTER, "counter", "Counter", ids.RIGA_CENTER),
    _record(ids.RIGA_CENTER_BOLT_FOOD, "aggregator", "Bolt Food", ids.RIGA_CENTER),
    _record(ids.OLD_TOWN_DINING_ROOM, "dining_room", "Dining room", ids.OLD_TOWN),
    _record(ids.OLD_TOWN_BOLT_FOOD, "aggregator", "Bolt Food", ids.OLD_TOWN),
]
