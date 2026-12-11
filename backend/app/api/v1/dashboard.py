from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.security import get_current_user
from app.api.v1.mastery import GAP_THRESHOLD, MASTERED_THRESHOLD
from app.models.user import User
from app.models.mastery import Mastery
from app.models.topic import Topic
from app.models.submission import Submission
from app.models.marks import Mark
from app.services.prereq_graph import annotate_readiness

router = APIRouter()


@router.get("/summary")
def get_summary(db: Session = Depends(get_db), user=Depends(get_current_user)):
    """Real dashboard data for the signed-in (or demo) user."""
    clerk_id = user.get("sub")
    u = db.query(User).filter(User.clerk_id == clerk_id).first()
    if not u:
        return {
            "overall_mastery": 0.0,
            "topics_mastered": 0,
            "topics_tracked": 0,
            "gap_count": 0,
            "submissions_graded": 0,
            "topics": [],
            "recent_submissions": [],
        }

    rows = (
        db.query(Mastery, Topic)
        .join(Topic, Topic.id == Mastery.topic_id)
        .filter(Mastery.user_id == u.id)
        .order_by(Topic.name.asc())
        .all()
    )
    readiness = annotate_readiness(db, u.id, [m.topic_id for m, _ in rows])
    topics = []
    for m, t in rows:
        r = readiness.get(str(m.topic_id), {})
        topics.append(
            {
                "id": str(m.topic_id),
                "topic_id": str(m.topic_id),
                "name": t.name,
                "topic": t.name,
                "score": m.score or 0.0,
                "attempts": m.attempts or 0,
                "gap": (m.score or 0.0) < GAP_THRESHOLD,
                "mastered": (m.score or 0.0) >= MASTERED_THRESHOLD,
                "prerequisites": r.get("prerequisites", []),
                "missing_prerequisites": r.get("missing_prerequisites", []),
                "ready": r.get("ready", True),
            }
        )

    overall = (
        round(sum(t["score"] for t in topics) / len(topics), 4) if topics else 0.0
    )
    submissions_graded = (
        db.query(Mark)
        .join(Submission, Submission.id == Mark.submission_id)
        .filter(Submission.user_id == u.id)
        .count()
    )

    recent_rows = (
        db.query(Submission, Topic.name, Mark)
        .outerjoin(Topic, Topic.id == Submission.topic_id)
        .outerjoin(Mark, Mark.submission_id == Submission.id)
        .filter(Submission.user_id == u.id)
        .order_by(Submission.created_at.desc())
        .limit(5)
        .all()
    )
    recent_submissions = [
        {
            "id": str(s.id),
            "topic_id": str(s.topic_id) if s.topic_id else None,
            "topic_name": topic_name,
            "status": s.status,
            "total_score": mark.total_score if mark else None,
            "max_score": mark.max_score if mark else None,
            "created_at": s.created_at.isoformat() if s.created_at else None,
        }
        for s, topic_name, mark in recent_rows
    ]

    return {
        "overall_mastery": overall,
        "topics_mastered": sum(1 for t in topics if t["mastered"]),
        "topics_tracked": len(topics),
        "gap_count": sum(1 for t in topics if t["gap"]),
        "submissions_graded": submissions_graded,
        "topics": topics,
        "recent_submissions": recent_submissions,
    }
