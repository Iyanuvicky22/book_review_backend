from passlib.context import CryptContext
from datetime import timedelta, datetime, timezone
import jwt
from trial.config import Config
import uuid
from trial.logger import logger

password_context = CryptContext(schemes=["bcrypt"])


def generate_password_hash(password: str) -> str:
    hash = password_context.hash(password)

    return hash


def verify_password(password: str, hash: str) -> bool:
    return password_context.verify(password, hash)


def create_access_token(
    user_data: dict,
    expiry: timedelta | None = None,
    refresh: bool = False,
):
    payload = {}

    payload["user"] = user_data

    if expiry is None:
        expiry = timedelta(seconds=Config.ACCESS_TOKEN_EXPIRY_SECONDS)

    payload["exp"] = datetime.now(timezone.utc) + expiry
    payload["jti"] = str(uuid.uuid4())
    payload["refresh"] = refresh

    token = jwt.encode(
        payload=payload, key=Config.JWT_SECRET_KEY, algorithm=Config.JWT_ALGORITHM
    )

    return token


def decode_token(token: str) -> dict:

    try:
        token_data = jwt.decode(
            jwt=token, key=Config.JWT_SECRET_KEY, algorithms=[Config.JWT_ALGORITHM]
        )
        return token_data
    except jwt.PyJWKError as e:
        logger.exception(e)
        return None
