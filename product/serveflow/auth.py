"""Access token check. The stub accepts any token."""

from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .errors import ApiError

bearer = HTTPBearer(
    scheme_name="AccessToken",
    description="Access token of your API client.",
    auto_error=False,
)


def require_token(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> None:
    if credentials is None:
        raise ApiError(
            401, "unauthorized", "Send an access token in the Authorization header."
        )
