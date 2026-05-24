import redis.asyncio as redis
from redis.exceptions import RedisError

from fastapi import HTTPException, status

from trial.config import Config
from trial.logger import logger

JTI_EXPIRY = 3600

token_blocklist = redis.Redis(host=Config.REDIS_HOST, port=Config.REDIS_PORT, db=0)


async def add_jti_to_blocklist(jti: str) -> None:
    try:
        await token_blocklist.set(
            name=jti,
            value="blocked",
            ex=JTI_EXPIRY,
        )
    except RedisError as e:
        logger.error(f"Redis blocklist write failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Logout service temporarily unavailable. Redis is not running.",
        )


async def token_in_blocklist(jti: str) -> bool:
    try:
        blocked_token = await token_blocklist.get(jti)
        return blocked_token is not None

    except RedisError as e:
        logger.error(f"Redis blocklist check failed: {e}")
        return False
