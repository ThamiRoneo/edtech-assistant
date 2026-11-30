from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel, ConfigDict, Field
from typing import Optional

from app.core.db import get_db
from app.core.security import get_current_user
from app.core.errors import NotFoundError
from app.models.user import User
from app.models.topic import Topic
from app.models.assessment import Assessment, AssessmentItem
from app.models.mastery import Mastery
from app.schemas.pagination import PaginationParams, PaginatedResponse
from app.services.question_bank import MATH_QUESTIONS

router = APIRouter()


class GenReq(BaseModel):
    model_config = ConfigDict()

    topic_id: Optional[str] = None
    count: int = Field(default=5, ge=1, le=10)


class SubmitReq(BaseModel):
    model_config = ConfigDict()

    answers: dict[str, str] = {}


@router.post("/generate")
def generate(req: GenReq, db: Session = Depends(get_db), user=Depends(get_current_user)):
    clerk_id = user.get("sub")
    u = db.query(User).filter(User.clerk_id == clerk_id).first()
    if not u:
        raise NotFoundError("User not found")

    difficulty = 0.5
    if req.topic_id:
        m = db.query(Mastery).filter(Mastery.user_id == u.id, Mastery.topic_id == req.topic_id).first()
        if m and m.score is not None:
            # lower mastery -> higher difficulty
            difficulty = max(0.2, min(0.9, 1.0 - m.score))

    pool = MATH_QUESTIONS
    topic_name = None
    if req.topic_id:
        topic = db.query(Topic).filter(Topic.id == req.topic_id).first()
        if topic:
            topic_name = topic.name
        selected = [q for q in MATH_QUESTIONS if q["topic"] == topic_name]
        if selected:
            pool = selected

    ranked = sorted(pool, key=lambda q: abs(q["difficulty"] - difficulty))
    if not ranked:
        ranked = MATH_QUESTIONS
    repeated = (ranked * ((req.count // len(ranked)) + 1))[: req.count]

    a = Assessment(user_id=u.id, topic_id=req.topic_id, difficulty=difficulty, status="ready")
    db.add(a)
    db.commit()
    db.refresh(a)

    for q in repeated:
        item = AssessmentItem(
            assessment_id=a.id,
            question_text=q["question"],
            choices=q["choices"],
            correct_answer=q["answer"],
            explanation=f"Review {q['topic']} fundamentals.",
        )
        db.add(item)
    db.commit()

    items = db.query(AssessmentItem).filter(AssessmentItem.assessment_id == a.id).all()
    return {
        "assessment_id": str(a.id),
        "difficulty": difficulty,
        "items": [
            {"id": str(it.id), "question_text": it.question_text, "choices": it.choices}
            for it in items
        ],
    }


@router.get("/bank")
def get_bank(page: PaginationParams = Depends(), db: Session = Depends(get_db)):
    from app.services.question_bank import MATH_QUESTIONS
    total = len(MATH_QUESTIONS)
    items = MATH_QUESTIONS[page.offset:page.offset + page.limit]
    return {"items": items, "total": total, "limit": page.limit, "offset": page.offset}


@router.get("/assessments")
def list_assessments(page: PaginationParams = Depends(), db: Session = Depends(get_db), user=Depends(get_current_user)):
    clerk_id = user.get("sub")
    u = db.query(User).filter(User.clerk_id == clerk_id).first()
    if not u:
        raise NotFoundError("User not found")
    q = db.query(Assessment).filter(Assessment.user_id == u.id).order_by(Assessment.created_at.desc())
    total = q.count()
    items = q.offset(page.offset).limit(page.limit).all()
    return {"items": [{"id": str(a.id), "topic_id": a.topic_id, "difficulty": a.difficulty, "status": a.status} for a in items], "total": total, "limit": page.limit, "offset": page.offset}


@router.post("/{assessment_id}/submit")
def submit_assessment(
    assessment_id: str,
    req: SubmitReq,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    clerk_id = user.get("sub")
    u = db.query(User).filter(User.clerk_id == clerk_id).first()
    if not u:
        raise NotFoundError("User not found")

    assessment = (
        db.query(Assessment)
        .filter(Assessment.id == assessment_id, Assessment.user_id == u.id)
        .first()
    )
    if not assessment:
        raise NotFoundError("Assessment not found")

    items = db.query(AssessmentItem).filter(AssessmentItem.assessment_id == assessment_id).all()
    total = len(items) or 1
    score = 0
    results = []
    for it in items:
        answer = req.answers.get(str(it.id))
        correct = bool(it.correct_answer) and answer == it.correct_answer
        if correct:
            score += 1
        results.append(
            {
                "item_id": str(it.id),
                "correct": correct,
                "correct_answer": it.correct_answer,
                "explanation": it.explanation,
            }
        )

    percentage = score / total
    if assessment.topic_id:
        m = db.query(Mastery).filter(
            Mastery.user_id == u.id, Mastery.topic_id == assessment.topic_id
        ).first()
        if not m:
            m = Mastery(user_id=u.id, topic_id=assessment.topic_id, score=percentage, attempts=1)
            db.add(m)
        else:
            alpha = 0.3
            m.score = alpha * percentage + (1 - alpha) * (m.score or 0)
            m.attempts = (m.attempts or 0) + 1

    assessment.status = "completed"
    db.commit()
    return {
        "score": score,
        "total": total,
        "percentage": percentage,
        "results": results,
    }
