import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

from fastapi.testclient import TestClient

from app.core.db import get_db
from app.core.security import get_current_user
from app.main import app
from app.models.marks import Mark
from app.models.submission import Submission
from app.models.user import User


class FakeQuery:
    def __init__(self, result):
        self.result = result

    def filter(self, *args):
        return self

    def first(self):
        return self.result


class FakeDB:
    def __init__(self, user, submission, mark):
        self.results = {User: user, Submission: submission, Mark: mark}

    def query(self, model):
        return FakeQuery(self.results[model])


def _fixtures(mark=True):
    user_id = uuid4()
    submission_id = uuid4()
    user = SimpleNamespace(id=user_id, clerk_id="demo-user", email="demo@example.com")
    submission = SimpleNamespace(id=submission_id, user_id=user_id)
    mark_row = (
        SimpleNamespace(
            id=uuid4(),
            submission_id=submission_id,
            scores=[{"name": "Correctness", "score": 2, "max": 2}],
            total_score=2,
            max_score=3,
            feedback="Good reasoning.",
            graded_by="llm",
            created_at=datetime.now(timezone.utc),
        )
        if mark
        else None
    )
    return user, submission, mark_row


def test_submission_mark_endpoint_returns_mark_for_owner():
    user, submission, mark = _fixtures()
    app.dependency_overrides[get_db] = lambda: FakeDB(user, submission, mark)
    app.dependency_overrides[get_current_user] = lambda: {"sub": "demo-user"}
    try:
        response = TestClient(app).get(f"/api/v1/submissions/{submission.id}/mark")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    body = response.json()
    assert body["submission_id"] == str(submission.id)
    assert body["total_score"] == 2
    assert body["feedback"] == "Good reasoning."


def test_submission_mark_endpoint_returns_404_when_mark_missing():
    user, submission, mark = _fixtures(mark=False)
    app.dependency_overrides[get_db] = lambda: FakeDB(user, submission, mark)
    app.dependency_overrides[get_current_user] = lambda: {"sub": "demo-user"}
    try:
        response = TestClient(app).get(f"/api/v1/submissions/{submission.id}/mark")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 404


def test_grading_fallback_does_not_award_credit(monkeypatch):
    from app.services.grading import GradingService

    async def unavailable(messages, model=None):
        raise RuntimeError("llm offline")

    monkeypatch.setattr(
        "app.services.grading.llm_client.grade_with_vision", unavailable
    )

    result = asyncio.run(
        GradingService().grade(
            "2 + 2 = 4", [], [{"name": "Correctness", "max_points": 2}]
        )
    )

    assert result["total_score"] == 0
    assert result["graded_by"] == "unavailable"
    assert "not scored" in result["feedback"]
