"""ServeFlow API application."""

from fastapi import Depends, FastAPI

from . import (
    connections,
    locations,
    menu_items,
    menus,
    orders,
    unavailable_items,
    webhooks,
)
from .auth import require_token
from .errors import UNAUTHORIZED, add_error_handlers

app = FastAPI(
    title="ServeFlow API",
    version="1.0.0",
    description="Connect your systems to ServeFlow.\n\n"
    "ServeFlow is a fictional product, and this API returns sample data.",
    openapi_tags=[
        {
            "name": "Locations",
            "description": "Restaurants, cafés, and other places of your "
            "organization. You manage locations in the management console. "
            "The API only reads them.",
        },
        {
            "name": "Menus",
            "description": "A menu defines what sales channels sell and for how "
            "much. One menu can serve many sales channels and locations. You "
            "create menus in the management console.",
        },
        {
            "name": "Menu items",
            "description": "Dishes, drinks, and combos of your organization. A "
            "menu item has no price: each menu sets its own.",
        },
        {
            "name": "Unavailable items",
            "description": "Menu items that guests temporarily can't order in a "
            "location, for example because an ingredient ran out. ServeFlow also "
            "updates this list when your warehouse system reports stock levels.",
        },
        {
            "name": "Connections",
            "description": "Connections between your locations and delivery "
            "aggregators. ServeFlow has built-in integrations: to turn one on, "
            "create a connection with your credentials. You connect warehouse "
            "systems and payment providers in the management console.",
        },
        {
            "name": "Orders",
            "description": "Orders from all sales channels. Orders come from the "
            "sales channels, so the API doesn't create them. You can accept or "
            "reject new orders from delivery aggregators.",
        },
        {
            "name": "Webhooks",
            "description": "ServeFlow sends events to your server when an order, "
            "an order line, a payment, or a refund appears or changes its status. "
            "You don't need to request the list of orders again and again.",
        },
    ],
    webhooks=webhooks.events,
)
add_error_handlers(app)

for resource in (
    locations,
    menus,
    menu_items,
    unavailable_items,
    connections,
    orders,
    webhooks,
):
    app.include_router(
        resource.router,
        prefix="/v1",
        dependencies=[Depends(require_token)],
        responses={401: UNAUTHORIZED},
    )


def build_openapi() -> dict:
    """Remove the 422 responses that FastAPI adds to every request with parameters.

    Endpoints that can return 422 describe it themselves with INVALID_REQUEST.
    """
    if app.openapi_schema is None:
        schema = FastAPI.openapi(app)
        for path in [*schema["paths"].values(), *schema["webhooks"].values()]:
            for operation in path.values():
                if "HTTPValidationError" in str(operation["responses"].get("422")):
                    del operation["responses"]["422"]
        schema["components"]["schemas"].pop("HTTPValidationError", None)
        schema["components"]["schemas"].pop("ValidationError", None)
        app.openapi_schema = schema
    return app.openapi_schema


app.openapi = build_openapi
