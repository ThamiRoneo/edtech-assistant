from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.security import get_current_user
from app.schemas.pagination import PaginatedResponse
from app.models.user import User
from app.models.mastery import Mastery
from app.models.topic import Topic
from app.services.prereq_graph import annotate_readiness

router = APIRouter()

# Single source of truth for mastery bands (also used by dashboard).
MASTERED_THRESHOLD = 0.75
GAP_THRESHOLD = 0.6


@router.get("/")
def get_mastery(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    # No response cache: mastery changes on every grade/assessment, and a
    # stale cache previously hid updates for up to 5 minutes.
    clerk_id = user.get("sub")
    u = db.query(User).filter(User.clerk_id == clerk_id).first()
    if not u:
        return PaginatedResponse.create([], 0, page, page_size)
    query = db.query(Mastery, Topic).join(Topic, Topic.id == Mastery.topic_id).filter(Mastery.user_id == u.id)
    total_items = query.count()
    rows = query.offset((page - 1) * page_size).limit(page_size).all()
    readiness = annotate_readiness(db, u.id, [m.topic_id for m, _ in rows])
    items = []
    for m, t in rows:
        r = readiness.get(str(m.topic_id), {})
        items.append(
            {
                "topic_id": str(m.topic_id),
                "topic": t.name,
                "score": m.score,
                "attempts": m.attempts,
                "gap": (m.score or 0) < GAP_THRESHOLD,
                "mastered": (m.score or 0) >= MASTERED_THRESHOLD,
                "prerequisites": r.get("prerequisites", []),
                "missing_prerequisites": r.get("missing_prerequisites", []),
                "ready": r.get("ready", True),
            }
        )
    return PaginatedResponse.create(items, total_items, page, page_size)


@router.get("/gaps")
def get_gaps(threshold: float = GAP_THRESHOLD, db: Session = Depends(get_db), user=Depends(get_current_user)):
    clerk_id = user.get("sub")
    u = db.query(User).filter(User.clerk_id == clerk_id).first()
    if not u:
        return []
    rows = (
        db.query(Mastery, Topic)
        .join(Topic, Topic.id == Mastery.topic_id)
        .filter(Mastery.user_id == u.id, Mastery.score < threshold)
        .order_by(Mastery.score.asc())
        .all()
    )
    readiness = annotate_readiness(db, u.id, [m.topic_id for m, _ in rows])
    gaps = []
    for m, t in rows:
        r = readiness.get(str(m.topic_id), {})
        missing = r.get("missing_prerequisites", [])
        if missing:
            action = "learn_prerequisite"
            rec_id = missing[0]["topic_id"]
            rec_name = missing[0]["name"]
        else:
            action = "practice"
            rec_id = str(m.topic_id)
            rec_name = t.name
        gaps.append(
            {
                "topic_id": str(m.topic_id),
                "topic": t.name,
                "name": t.name,
                "score": m.score,
                "attempts": m.attempts,
                "last_updated": m.last_updated.isoformat() if m.last_updated else None,
                "threshold": threshold,
                "recommended_action": action,
                "recommended_topic_id": rec_id,
                "recommended_topic": rec_name,
                "prerequisites": r.get("prerequisites", []),
                "missing_prerequisites": missing,
                "ready": r.get("ready", not missing),
            }
        )
    return gaps
