import base64
from datetime import datetime, timedelta, timezone

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from jose import jwt

from app.core import security as security_module
from app.core.config import Settings, settings
from app.core.db import get_db
from app.main import app as main_app


demo_test_app = FastAPI()


@demo_test_app.get("/protected")
async def protected(user=Depends(security_module.get_current_user)):
    return user


def bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def demo_token(secret: str, *, expired: bool = False, demo: bool = True) -> str:
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(seconds=-60 if expired else 900)
    payload = {
        "sub": "demo-user",
        "email": "demo@example.com",
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
    }
    if demo:
        payload["demo"] = True
    return jwt.encode(payload, secret, algorithm="HS256")


def test_demo_token_is_accepted_when_demo_mode_is_on(monkeypatch):
    monkeypatch.setattr(settings, "DEMO_MODE", True, raising=False)
    monkeypatch.setattr(settings, "DEMO_JWT_SECRET", "demo-test-secret", raising=False)
    monkeypatch.setattr(settings, "CLERK_JWKS_URL", "")

    response = TestClient(demo_test_app).get(
        "/protected", headers=bearer(demo_token("demo-test-secret"))
    )

    assert response.status_code == 200
    assert response.json()["sub"] == "demo-user"
    assert response.json()["email"] == "demo@example.com"
    assert response.json()["demo"] is True


def test_demo_token_is_not_accepted_when_demo_mode_is_off(monkeypatch):
    monkeypatch.setattr(settings, "DEMO_MODE", False, raising=False)
    monkeypatch.setattr(settings, "DEMO_JWT_SECRET", "demo-test-secret", raising=False)
    monkeypatch.setattr(settings, "CLERK_JWKS_URL", "")

    response = TestClient(demo_test_app).get(
        "/protected", headers=bearer(demo_token("demo-test-secret"))
    )

    assert response.status_code != 200
    assert response.json()["detail"] == "JWKS not configured"


def test_missing_token_still_returns_401_in_demo_mode(monkeypatch):
    monkeypatch.setattr(settings, "DEMO_MODE", True, raising=False)
    monkeypatch.setattr(settings, "DEMO_JWT_SECRET", "demo-test-secret", raising=False)

    response = TestClient(demo_test_app).get("/protected")

    assert response.status_code == 401
    assert response.json()["detail"] == "Not authenticated"


def test_expired_demo_token_is_rejected(monkeypatch):
    monkeypatch.setattr(settings, "DEMO_MODE", True, raising=False)
    monkeypatch.setattr(settings, "DEMO_JWT_SECRET", "demo-test-secret", raising=False)
    monkeypatch.setattr(settings, "CLERK_JWKS_URL", "")

    response = TestClient(demo_test_app).get(
        "/protected", headers=bearer(demo_token("demo-test-secret", expired=True))
    )

    assert response.status_code != 200


def test_demo_token_without_demo_claim_falls_through_to_clerk(monkeypatch):
    monkeypatch.setattr(settings, "DEMO_MODE", True, raising=False)
    monkeypatch.setattr(settings, "DEMO_JWT_SECRET", "demo-test-secret", raising=False)
    monkeypatch.setattr(settings, "CLERK_JWKS_URL", "")

    token = demo_token("demo-test-secret", demo=False)
    response = TestClient(demo_test_app).get("/protected", headers=bearer(token))

    assert response.status_code != 200
    assert response.json()["detail"] == "JWKS not configured"


def test_clerk_jwt_path_is_unchanged(monkeypatch):
    monkeypatch.setattr(settings, "DEMO_MODE", False, raising=False)
    monkeypatch.setattr(settings, "CLERK_ISSUER", "")
    monkeypatch.setattr(settings, "CLERK_AUDIENCE", "")

    clerk_secret = b"clerk-test-secret"
    jwk = {
        "kid": "clerk-test-kid",
        "alg": "HS256",
        "kty": "oct",
        "k": base64.urlsafe_b64encode(clerk_secret).decode().rstrip("="),
    }
    clerk_token = jwt.encode(
        {"sub": "clerk-user", "email": "clerk@example.com"},
        clerk_secret,
        algorithm="HS256",
        headers={"kid": "clerk-test-kid"},
    )

    async def fake_get_jwks():
        return {"keys": [jwk]}

    monkeypatch.setattr(security_module, "get_jwks", fake_get_jwks)

    response = TestClient(demo_test_app).get("/protected", headers=bearer(clerk_token))

    assert response.status_code == 200
    assert response.json()["sub"] == "clerk-user"


def test_demo_token_endpoint_is_disabled_when_demo_mode_is_off(monkeypatch):
    monkeypatch.setattr(settings, "DEMO_MODE", False, raising=False)

    response = TestClient(main_app).post("/api/v1/demo/token")

    assert response.status_code == 404


def test_demo_token_endpoint_mints_token_and_seeds_data(monkeypatch):
    monkeypatch.setattr(settings, "DEMO_MODE", True, raising=False)
    monkeypatch.setattr(settings, "DEMO_JWT_SECRET", "demo-test-secret", raising=False)
    monkeypatch.setattr(settings, "DEMO_USER_ID", "demo-user", raising=False)
    monkeypatch.setattr(settings, "DEMO_USER_EMAIL", "demo@example.com", raising=False)

    seeded = {}

    def fake_seed(db):
        seeded["called"] = True
        return "11111111-1111-1111-1111-111111111111", [{"name": "fractions"}]

    monkeypatch.setattr("app.api.v1.demo.seed_demo_data", fake_seed)
    main_app.dependency_overrides[get_db] = lambda: object()
    try:
        response = TestClient(main_app).post("/api/v1/demo/token")
    finally:
        main_app.dependency_overrides.clear()

    assert response.status_code == 200
    body = response.json()
    assert body["user_id"] == "11111111-1111-1111-1111-111111111111"
    assert body["topics"] == [{"name": "fractions"}]
    payload = jwt.decode(body["token"], "demo-test-secret", algorithms=["HS256"])
    assert payload["sub"] == "demo-user"
    assert payload["demo"] is True
    assert seeded["called"] is True


def test_cors_origins_are_trimmed(monkeypatch):
    monkeypatch.setenv(
        "CORS_ORIGINS", " https://one.example.com , https://two.example.com "
    )

    assert Settings().CORS_ORIGINS == [
        "https://one.example.com",
        "https://two.example.com",
    ]


def test_demo_mode_requires_a_secret(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.setenv("DEMO_MODE", "true")
    monkeypatch.setenv("DEMO_JWT_SECRET", "")

    with pytest.raises(RuntimeError, match="DEMO_JWT_SECRET"):
        Settings().validate()
