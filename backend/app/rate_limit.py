import logging

from redis import Redis, RedisError

from app.config import get_settings
from app.errors import TooManyRequestsError

logger = logging.getLogger(__name__)


def _login_key(client_ip: str, email: str) -> str:
    return f"ratelimit:login:{client_ip}:{email.strip().lower()}"


def check_login_attempt(redis: Redis, client_ip: str, email: str) -> None:
    """Count a login attempt in a fixed window; raise when the limit is exceeded.

    Fails open: if Redis is down, logins still work (and a warning is logged).
    """
    settings = get_settings()
    key = _login_key(client_ip, email)
    try:
        pipe = redis.pipeline()
        pipe.set(key, 0, ex=settings.login_window_seconds, nx=True)
        pipe.incr(key)
        pipe.ttl(key)
        _, attempts, ttl = pipe.execute()
    except RedisError:
        logger.warning("Login rate limiter unavailable, allowing the attempt", exc_info=True)
        return

    if attempts > settings.login_max_attempts:
        retry_after = max(int(ttl), 1)
        raise TooManyRequestsError(
            f"Too many login attempts. Try again in {retry_after} seconds.",
            headers={"Retry-After": str(retry_after)},
        )


def reset_login_attempts(redis: Redis, client_ip: str, email: str) -> None:
    try:
        redis.delete(_login_key(client_ip, email))
    except RedisError:
        logger.warning("Could not reset login attempts", exc_info=True)
