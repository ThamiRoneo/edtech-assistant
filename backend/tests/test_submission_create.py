import uuid

from fastapi.testclient import TestClient

from app.core.db import get_db
from app.core.security import get_current_user
from app.main import app
from app.api.v1 import submissions


class FakeQuery:
    def __init__(self, db, model):
        self.db = db
        self.model = model

    def filter(self, *args):
        return self

    def first(self):
        from app.models.user import User

        if self.model is User and self.db.users:
            return self.db.users[0]
        return None


class FakeDB:
    def __init__(self):
        self.users = []
        self.submissions = []

    def query(self, model):
        return FakeQuery(self, model)

    def add(self, obj):
        from app.models.user import User
        from app.models.submission import Submission

        if isinstance(obj, User) and not getattr(obj, "id", None):
            obj.id = uuid.uuid4()
            self.users.append(obj)
        elif isinstance(obj, Submission) and not getattr(obj, "id", None):
            obj.id = uuid.uuid4()
            self.submissions.append(obj)

    def commit(self):
        return None

    def refresh(self, obj):
        return None


def test_create_submission_does_not_500(monkeypatch):
    db = FakeDB()
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_current_user] = lambda: {
        "sub": "demo-user",
        "email": "demo@example.com",
    }
    monkeypatch.setattr(submissions, "redis_client", None)
    monkeypatch.setattr(submissions.grade_submission, "delay", lambda *a, **k: None)
    try:
        response = TestClient(app).post(
            "/api/v1/submissions/", json={"content_text": "2+2=4", "image_keys": []}
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200, response.text
    assert response.json()["status"] == "pending"
