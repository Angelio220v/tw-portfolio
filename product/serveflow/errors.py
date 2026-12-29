"""One error format for the whole API."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field


class Error(BaseModel):
    code: str = Field(
        description="Error code for your application to handle.",
        examples=["location_not_found"],
    )
    message: str = Field(
        description="Explanation for a developer. The text can change.",
        examples=["Location loc_999 doesn't exist."],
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
INVALID_REQUEST = error_response(
    "A request parameter is invalid.",
    "invalid_request",
    "limit: Input should be less than or equal to 100",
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
        error = Error(
            code="invalid_request", message=f"{first['loc'][-1]}: {first['msg']}"
        )
        return JSONResponse(error.model_dump(), status_code=422)
