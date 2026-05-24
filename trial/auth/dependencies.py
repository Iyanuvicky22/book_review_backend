from fastapi.security import HTTPBearer
from fastapi.security.http import HTTPAuthorizationCredentials
from fastapi.exceptions import HTTPException
from fastapi import Request, status

from .utils import decode_token
from trial.db.redis import token_in_blocklist


class TokenBearer(HTTPBearer):
    """
    Base token bearer class.

    Responsibilities:
    1. Extract token from Authorization header.
    2. Decode the token.
    3. Allow child classes to verify whether token type is valid.
    """

    def __init__(self, auto_error: bool = True):
        super().__init__(auto_error=auto_error)

    async def __call__(self, request: Request) -> HTTPAuthorizationCredentials | None:
        creds = await super().__call__(request)

        if creds is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Authorization credentials missing",
            )

        if creds.scheme.lower() != "bearer":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Invalid authentication scheme",
            )

        token = creds.credentials

        token_data = decode_token(token)

        if not self.token_valid(token):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "error": "Invalid or expired token",
                    "resolution": "Please get new token",
                },
            )

        if await token_in_blocklist(token_data["jti"]):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "error": "This token is invalid or has been revoked.",
                    "resolution": "Please get new token",
                },
            )

        self.verify_token_data(token_data)

        return token_data

    def token_valid(self, token: str) -> bool:

        token_data = decode_token(token)

        return token_data is not None

    def verify_token_data(self, token_data: dict) -> None:
        """
        This method must be overridden by child classes.
        """
        raise NotImplementedError("Please override this method in child classes.")


class AccessTokenBearer(TokenBearer):
    """
    Use this dependency for routes that require access tokens.
    It rejects refresh tokens.
    """

    def verify_token_data(self, token_data: dict) -> None:
        if token_data.get("refresh") is True:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Please provide an access token",
            )


class RefreshTokenBearer(TokenBearer):
    """
    Use this dependency for routes that require refresh tokens.
    It rejects access tokens.
    """

    def verify_token_data(self, token_data: dict) -> None:
        if token_data.get("refresh") is False:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Please provide a refresh token",
            )
