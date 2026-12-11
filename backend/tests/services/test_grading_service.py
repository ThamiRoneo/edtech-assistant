import asyncio

from app.services.grading import grading_service
from app.services.llm import llm_client


def test_grading_service_builds_messages(monkeypatch):
    called = {}

    async def fake_grade_with_vision(messages, model=None):
        called["messages"] = messages
        return {"scores": [{"name": "x", "score": 5, "max": 99}], "total_score": 5, "max_score": 99, "feedback": "ok"}

    monkeypatch.setattr(llm_client, "grade_with_vision", fake_grade_with_vision)
    res = asyncio.run(grading_service.grade("2+2=?", [], [{"name": "x", "max_points": 1}]))

    assert called["messages"][0]["role"] == "system"
    # Server-side normalization clamps to the rubric cap and recomputes totals.
    assert res["scores"] == [{"name": "x", "score": 1.0, "max": 1.0, "comment": ""}]
    assert res["total_score"] == 1.0
    assert res["max_score"] == 1.0
    assert res["graded_by"] == "llm"
