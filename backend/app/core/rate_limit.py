"""Rate limiting backed by Redis when available.

Identity resolution (in order):
1. Authenticated user id from the `user` dependency kwarg (`sub`).
2. First `X-Forwarded-For` entry, but only when the direct peer is in
   `TRUSTED_PROXIES` (otherwise the header is attacker-controlled).
3. Direct peer IP.

Redis is the shared store across processes. If Redis is unavailable we
fall back to a per-process in-memory limiter, unless
`RATE_LIMIT_FAIL_CLOSED=true`, in which case we fail closed with 503.
"""

from collections import defaultdict
from functools import wraps
from time import time

from fastapi import HTTPException, Request

from app.core.config import settings
from app.core.redis import get_redis

_requests = defaultdict(list)


def _client_ip(request: Request) -> str:
    peer = request.client.host if getattr(request, "client", None) else "unknown"
    if peer in settings.TRUSTED_PROXIES:
        forwarded = request.headers.get("x-forwarded-for", "")
        first = forwarded.split(",")[0].strip()
        if first:
            return first
    return peer


def _identity(request: Request, kwargs: dict, endpoint: str) -> str:
    user = kwargs.get("user")
    if isinstance(user, dict) and user.get("sub"):
        return f"{endpoint}:user:{user['sub']}"
    return f"{endpoint}:ip:{_client_ip(request)}"


def _check_memory(key: str, max_requests: int, window_seconds: int) -> bool:
    now = time()
    bucket = [t for t in _requests[key] if now - t < window_seconds]
    _requests[key] = bucket
    if len(bucket) >= max_requests:
        return False
    bucket.append(now)
    return True


def _check_redis(client, key: str, max_requests: int, window_seconds: int) -> bool:
    count = client.incr(key)
    if count == 1:
        client.expire(key, window_seconds)
    return count <= max_requests


def _enforce(key: str, max_requests: int, window_seconds: int) -> None:
    client = get_redis()
    if client is not None:
        try:
            if _check_redis(client, key, max_requests, window_seconds):
                return
            raise HTTPException(status_code=429, detail="Too many requests")
        except HTTPException:
            raise
        except Exception:
            if settings.RATE_LIMIT_FAIL_CLOSED:
                raise HTTPException(status_code=503, detail="Rate limiter unavailable")
            # Fall through to in-memory limiter.
    if not _check_memory(key, max_requests, window_seconds):
        raise HTTPException(status_code=429, detail="Too many requests")


def rate_limit(max_requests: int = 10, window_seconds: int = 60):
    def decorator(func):
        endpoint = f"{func.__module__}:{func.__qualname__}"

        def _key_for(args, kwargs) -> str | None:
            request = kwargs.get("request") or next(
                (arg for arg in args if isinstance(arg, Request)), None
            )
            if request is None:
                return None
            return _identity(request, kwargs, endpoint)

        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            key = _key_for(args, kwargs)
            if key is not None:
                _enforce(key, max_requests, window_seconds)
            return await func(*args, **kwargs)

        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            key = _key_for(args, kwargs)
            if key is not None:
                _enforce(key, max_requests, window_seconds)
            return func(*args, **kwargs)

        import inspect

        if inspect.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper

    return decorator
