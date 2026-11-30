from app.tasks.celery_app import celery_app
from app.tasks.grading import grade_submission

__all__ = ["celery_app", "grade_submission"]
