try:
    import redis
except Exception:
    redis = None

from app.core.config import settings
import json


class SessionService:
    def __init__(self):
        self.client = None
        if redis:
            try:
                self.client = redis.from_url(settings.REDIS_URL)
            except Exception:
                self.client = None

    def get(self, key: str):
        if not self.client:
            return None
        try:
            data = self.client.get(key)
            if not data:
                return None
            value = json.loads(data)
            # History must be a list of messages; anything else is poisoned.
            return value if isinstance(value, list) else None
        except Exception:
            return None

    def delete(self, key: str):
        if not self.client:
            return False
        try:
            self.client.delete(key)
            return True
        except Exception:
            return False

    def set(self, key: str, value, ttl: int = 3600):
        if not self.client:
            return False
        try:
            self.client.setex(key, ttl, json.dumps(value))
            return True
        except Exception:
            return False


session_service = SessionService()
