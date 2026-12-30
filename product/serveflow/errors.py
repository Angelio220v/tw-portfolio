"""One error format for the whole API."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from . import sample_ids as ids


class Error(BaseModel):
    code: str = Field(
        description="Error code for your application to handle.",
        examples=["location_not_found"],
    )
    message: str = Field(
        description="Explanation for a developer. The text can change.",
        examples=[f"Location {ids.UNKNOWN} doesn't exist."],
    )


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str):
        self.status = status
        self.error = Error(code=code, message=message)


def error_response(description: str, code: str, message: str) -> dict:
    """Describe an error response with an example for the OpenAPI specification."""
    example = {"code": code, "message": message}
    return {
        "model": Error,
        "description": description,
        "content": {"application/json": {"example": example}},
    }


UNAUTHORIZED = error_response(
    "The access token is missing.",
    "unauthorized",
    "Send an access token in the Authorization header.",
)


def invalid_request(message: str) -> dict:
    return error_response(
        "A parameter or a field is invalid.", "invalid_request", message
    )


def invalid_id(name: str) -> dict:
    return error_response(
        "An ID in the path isn't a valid UUID.",
        "invalid_request",
        f"{name}: Input should be a valid UUID",
    )


INVALID_QUERY = error_response(
    "A query parameter is invalid.",
    "invalid_request",
    "page: Input should be greater than or equal to 1",
)


def add_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def handle_api_error(request: Request, exc: ApiError) -> JSONResponse:
        return JSONResponse(exc.error.model_dump(), status_code=exc.status)

    @app.exception_handler(RequestValidationError)
    async def handle_invalid_request(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        first = exc.errors()[0]
        # loc is, for example, ("query", "limit") or ("body", "name").
        field = ".".join(str(part) for part in first["loc"][1:]) or "body"
        error = Error(code="invalid_request", message=f"{field}: {first['msg']}")
        return JSONResponse(error.model_dump(), status_code=422)
