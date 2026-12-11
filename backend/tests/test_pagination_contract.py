from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.core.db import get_db
from app.core.security import get_current_user
from app.main import app
from app.schemas.pagination import PaginationParams


class FakeQuery:
    def __init__(self, rows):
        self.rows = rows
        self.offset_value = None
        self.limit_value = None

    def order_by(self, *args):
        return self

    def count(self):
        return len(self.rows)

    def offset(self, value):
        self.offset_value = value
        return self

    def limit(self, value):
        self.limit_value = value
        return self

    def all(self):
        start = self.offset_value or 0
        end = start + (self.limit_value or len(self.rows))
        return self.rows[start:end]


def test_pagination_params_expose_offset_and_limit():
    params = PaginationParams(page=3, page_size=5)

    assert params.offset == 10
    assert params.skip == 10
    assert params.limit == 5


def test_knowledge_chunks_endpoint_uses_pagination_offset():
    rows = [
        SimpleNamespace(id="chunk-1", source="a.md", content="A" * 250),
        SimpleNamespace(id="chunk-2", source="b.md", content="B" * 250),
    ]
    db = SimpleNamespace(query=lambda _model: FakeQuery(rows))
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_current_user] = lambda: {"sub": "demo-user"}
    try:
        response = TestClient(app).get(
            "/api/v1/knowledge/chunks", params={"page": 2, "page_size": 1}
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 2
    assert body["offset"] == 1
    assert body["limit"] == 1
    assert len(body["items"]) == 1
    assert body["items"][0]["id"] == "chunk-2"
    assert len(body["items"][0]["content"]) == 200


def test_assessment_bank_endpoint_uses_pagination_offset():
    # Bank is authenticated and never exposes answers.
    app.dependency_overrides[get_current_user] = lambda: {"sub": "demo-user"}
    try:
        response = TestClient(app).get(
            "/api/v1/assessments/bank", params={"page": 2, "page_size": 1}
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    body = response.json()
    assert body["offset"] == 1
    assert body["limit"] == 1
    assert len(body["items"]) == 1
    assert "answer" not in body["items"][0]
