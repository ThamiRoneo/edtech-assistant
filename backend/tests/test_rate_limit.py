from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.core import rate_limit as rl
from app.core.config import Settings, settings


def make_request(peer="203.0.113.10", forwarded=None):
    headers = {}
    if forwarded is not None:
        headers["x-forwarded-for"] = forwarded
    return SimpleNamespace(client=SimpleNamespace(host=peer), headers=headers)


def test_identity_prefers_authenticated_user(monkeypatch):
    monkeypatch.setattr(settings, "TRUSTED_PROXIES", [], raising=False)
    key = rl._identity(make_request(), {"user": {"sub": "user-123"}}, "ep")
    assert key == "ep:user:user-123"


def test_forwarded_for_honored_only_from_trusted_proxy(monkeypatch):
    monkeypatch.setattr(settings, "TRUSTED_PROXIES", ["10.0.0.1"], raising=False)

    trusted = rl._identity(
        make_request(peer="10.0.0.1", forwarded="198.51.100.7, 10.0.0.1"), {}, "ep"
    )
    assert trusted == "ep:ip:198.51.100.7"

    untrusted = rl._identity(
        make_request(peer="203.0.113.10", forwarded="198.51.100.7"), {}, "ep"
    )
    assert untrusted == "ep:ip:203.0.113.10"


def test_memory_limiter_enforces_and_isolates_keys():
    rl._requests.clear()
    assert rl._check_memory("ep:a", max_requests=2, window_seconds=60) is True
    assert rl._check_memory("ep:a", max_requests=2, window_seconds=60) is True
    assert rl._check_memory("ep:a", max_requests=2, window_seconds=60) is False
    # A different identity/endpoint has its own bucket.
    assert rl._check_memory("ep:b", max_requests=2, window_seconds=60) is True


class FakeRedis:
    def __init__(self):
        self.values = {}
        self.expiries = {}

    def incr(self, key):
        self.values[key] = self.values.get(key, 0) + 1
        return self.values[key]

    def expire(self, key, seconds):
        self.expiries[key] = seconds
        return True


def test_redis_limiter_enforces_with_expiry(monkeypatch):
    fake = FakeRedis()
    monkeypatch.setattr(rl, "get_redis", lambda: fake)

    rl._enforce("ep:a", max_requests=2, window_seconds=60)
    rl._enforce("ep:a", max_requests=2, window_seconds=60)
    with pytest.raises(HTTPException) as exc:
        rl._enforce("ep:a", max_requests=2, window_seconds=60)

    assert exc.value.status_code == 429
    assert fake.expiries["ep:a"] == 60


def test_demo_mode_rejected_in_production(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("DEMO_MODE", "true")
    monkeypatch.setenv("DEMO_JWT_SECRET", "some-secret")
    monkeypatch.setenv("CLERK_SECRET_KEY", "sk_test_x")
    monkeypatch.setenv("CLERK_JWKS_URL", "https://example.com/jwks")
    monkeypatch.setenv("OPENAI_API_KEY", "key")
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:p@db.example.com/db")
    monkeypatch.setenv("REDIS_URL", "redis://redis.example.com:6379/0")

    with pytest.raises(RuntimeError, match="DEMO_MODE"):
        Settings().validate()
