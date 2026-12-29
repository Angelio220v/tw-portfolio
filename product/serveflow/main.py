"""ServeFlow API application."""

from fastapi import Depends, FastAPI

from . import locations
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
    ],
)
add_error_handlers(app)

app.include_router(
    locations.router,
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
        for path in schema["paths"].values():
            for operation in path.values():
                if "HTTPValidationError" in str(operation["responses"].get("422")):
                    del operation["responses"]["422"]
        schema["components"]["schemas"].pop("HTTPValidationError", None)
        schema["components"]["schemas"].pop("ValidationError", None)
        app.openapi_schema = schema
    return app.openapi_schema


app.openapi = build_openapi
