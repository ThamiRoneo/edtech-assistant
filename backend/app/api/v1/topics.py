from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.security import get_current_user
from app.core.errors import NotFoundError
from app.models.topic import Topic
from app.models.user import User
from app.services.prereq_graph import (
    direct_dependents,
    direct_prerequisites,
    readiness_for_topic,
    seed_topics_and_prerequisites,
)

router = APIRouter()


def _topic_payload(db: Session, topic: Topic) -> dict:
    return {
        "id": str(topic.id),
        "topic_id": str(topic.id),
        "name": topic.name,
        "grade_level": topic.grade_level,
        "prerequisites": [
            {"topic_id": str(p.id), "name": p.name}
            for p in direct_prerequisites(db, topic.id)
        ],
        "dependents": [
            {"topic_id": str(p.id), "name": p.name}
            for p in direct_dependents(db, topic.id)
        ],
    }


@router.get("/")
def list_topics(db: Session = Depends(get_db), user=Depends(get_current_user)):
    rows = db.query(Topic).order_by(Topic.name.asc()).all()
    # Lazily seed the canonical curriculum graph on first read so the
    # endpoint is useful before an explicit /knowledge/seed call.
    if not rows:
        seed_topics_and_prerequisites(db)
        rows = db.query(Topic).order_by(Topic.name.asc()).all()
    return [_topic_payload(db, t) for t in rows]


@router.get("/{topic_id}")
def get_topic(topic_id: str, db: Session = Depends(get_db), user=Depends(get_current_user)):
    topic = db.query(Topic).filter(Topic.id == topic_id).first()
    if not topic:
        raise NotFoundError("Topic not found")
    payload = _topic_payload(db, topic)
    clerk_id = user.get("sub")
    u = db.query(User).filter(User.clerk_id == clerk_id).first()
    if u:
        readiness = readiness_for_topic(db, u.id, topic.id)
        payload["prerequisites_detail"] = readiness["prerequisites"]
        payload["missing_prerequisites"] = readiness["missing_prerequisites"]
        payload["ready"] = readiness["ready"]
    return payload
