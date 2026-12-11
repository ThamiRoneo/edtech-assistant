import json
from typing import Any, Dict, List, Tuple

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.db import get_db
from app.core.rate_limit import rate_limit
from app.core.security import create_demo_token
from app.models.knowledge import KnowledgeChunk
from app.models.mastery import Mastery
from app.models.rubric import Rubric
from app.models.topic import Topic
from app.models.user import User
from app.services.curriculum import CURRICULUM_SEED
from app.services.embeddings import embedding_service

router = APIRouter()

DEMO_TOPICS = ("fractions", "algebra", "geometry")


def _rubric_criteria(topic_name: str) -> List[Dict[str, Any]]:
    return [
        {
            "name": "Correctness",
            "max_points": 2,
            "description": f"The solution to the {topic_name} problem is correct.",
        },
        {
            "name": "Reasoning",
            "max_points": 1,
            "description": "The steps shown justify the answer.",
        },
    ]


def seed_demo_data(db: Session) -> Tuple[str, List[Dict[str, Any]]]:
    user = db.query(User).filter(User.clerk_id == settings.DEMO_USER_ID).first()
    if not user:
        user = User(clerk_id=settings.DEMO_USER_ID, email=settings.DEMO_USER_EMAIL)
        db.add(user)
        db.flush()

    topics: List[Dict[str, Any]] = []
    for name in DEMO_TOPICS:
        topic = db.query(Topic).filter(Topic.name == name).first()
        if not topic:
            topic = Topic(name=name, grade_level="K-12")
            db.add(topic)
            db.flush()

        if not db.query(Rubric).filter(Rubric.topic_id == topic.id).first():
            db.add(
                Rubric(
                    topic_id=topic.id,
                    title=f"{name.title()} demo rubric",
                    criteria=_rubric_criteria(name),
                )
            )

        if not db.query(Mastery).filter(
            Mastery.user_id == user.id, Mastery.topic_id == topic.id
        ).first():
            db.add(Mastery(user_id=user.id, topic_id=topic.id, score=0.0, attempts=0.0))

        topics.append({"id": str(topic.id), "name": name, "grade_level": "K-12"})

    for item in CURRICULUM_SEED:
        exists = db.query(KnowledgeChunk).filter(
            KnowledgeChunk.source == item["source"],
            KnowledgeChunk.content == item["content"],
        ).first()
        if not exists:
            emb = embedding_service.embed_text(item["content"])
            embedding = emb if emb and len(emb) == 1536 and any(x != 0 for x in emb) else None
            db.add(
                KnowledgeChunk(
                    source=item["source"],
                    content=item["content"],
                    embedding=embedding,
                    metadata_=json.dumps(item.get("metadata", {})),
                )
            )

    db.commit()
    return str(user.id), topics


@router.post("/token")
@rate_limit(max_requests=10, window_seconds=900)
def issue_demo_token(request: Request, db: Session = Depends(get_db)) -> Dict[str, Any]:
    if not settings.DEMO_MODE:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")

    user_id, topics = seed_demo_data(db)
    return {
        "token": create_demo_token(),
        "user_id": user_id,
        "topics": topics,
    }
