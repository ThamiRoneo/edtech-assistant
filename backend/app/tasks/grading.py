from app.tasks.celery_app import celery_app
from app.core.db import SessionLocal
from app.models.submission import Submission
from app.models.marks import Mark
from app.models.rubric import Rubric
from app.models.mastery import Mastery
from app.models.topic import Topic
import asyncio

from app.services.context import build_curriculum_context
from app.services.grading import grading_service


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def grade_submission(self, submission_id: str):
    db = SessionLocal()
    try:
        sub = db.query(Submission).filter(Submission.id == submission_id).first()
        if not sub:
            return
        sub.status = "grading"
        db.commit()

        # Idempotency: a retry after a partial run must not re-grade or
        # violate the unique mark per submission.
        existing_mark = db.query(Mark).filter(Mark.submission_id == sub.id).first()
        if existing_mark:
            sub.status = "graded" if existing_mark.graded_by == "llm" else "needs_review"
            db.commit()
            return

        rubric = (
            db.query(Rubric)
            .filter(Rubric.topic_id == sub.topic_id)
            .order_by(Rubric.created_at.asc())
            .first()
        )
        rubric_criteria = rubric.criteria if rubric and rubric.criteria else []

        topic_name = None
        if sub.topic_id:
            topic = db.query(Topic).filter(Topic.id == sub.topic_id).first()
            topic_name = topic.name if topic else None
        try:
            context_text = build_curriculum_context(
                db,
                query_text=sub.content_text or "",
                topic_name=topic_name,
            )
        except Exception:
            context_text = ""

        result = asyncio.run(
            grading_service.grade(
                sub.content_text,
                sub.image_keys or [],
                rubric_criteria,
                context_text=context_text or None,
            )
        )

        graded_by = result.get("graded_by", "llm")
        status = "graded" if graded_by == "llm" else "needs_review"

        from datetime import datetime, timezone

        mark = Mark(
            submission_id=sub.id,
            rubric_id=rubric.id if rubric else None,
            scores=result.get("scores", []),
            total_score=result.get("total_score", 0),
            max_score=result.get("max_score", 1) or 1,
            feedback=result.get("feedback", ""),
            graded_by=graded_by,
            created_at=datetime.now(timezone.utc),
        )
        db.add(mark)
        sub.status = status

        if status == "graded" and sub.topic_id and mark.max_score and mark.max_score > 0:
            m = db.query(Mastery).filter(Mastery.user_id == sub.user_id, Mastery.topic_id == sub.topic_id).first()
            ratio = max(0.0, min(1.0, mark.total_score / mark.max_score))
            if not m:
                m = Mastery(user_id=sub.user_id, topic_id=sub.topic_id, score=ratio, attempts=1)
                db.add(m)
            else:
                alpha = 0.3
                m.score = max(0.0, min(1.0, alpha * ratio + (1 - alpha) * (m.score or 0)))
                m.attempts = (m.attempts or 0) + 1
        db.commit()
    except Exception as e:
        db.rollback()
        sub = db.query(Submission).filter(Submission.id == submission_id).first()
        if sub:
            sub.status = "failed"
            db.commit()
        raise self.retry(exc=e)
    finally:
        db.close()
