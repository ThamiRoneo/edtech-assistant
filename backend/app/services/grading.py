import base64
import json
import mimetypes
from typing import Any, Dict, List, Optional

from app.services.llm import llm_client
from app.services.storage import storage_service
from app.core.config import settings

_IMAGE_TYPES = {"image/png", "image/jpeg", "image/jpg", "image/webp"}


def _unavailable(rubric_criteria: List[Dict[str, Any]], feedback: str) -> Dict[str, Any]:
    maxs = sum(float(c.get("max_points", 1) or 1) for c in rubric_criteria) or 1
    return {
        "scores": [],
        "total_score": 0,
        "max_score": maxs,
        "feedback": feedback,
        "graded_by": "unavailable",
    }


def _image_part(key: str) -> Optional[Dict[str, Any]]:
    """Resolve a stored image key to a vision-model image part, or None."""
    fetched = storage_service.get_object_bytes(key)
    if not fetched:
        return None
    data, content_type = fetched
    mime = (content_type or "").lower()
    if mime not in _IMAGE_TYPES:
        guessed, _ = mimetypes.guess_type(key)
        mime = (guessed or "").lower()
    if mime == "image/jpg":
        mime = "image/jpeg"
    if mime not in _IMAGE_TYPES:
        return None
    encoded = base64.b64encode(data).decode("ascii")
    return {
        "type": "image_url",
        "image_url": {"url": f"data:{mime};base64,{encoded}"},
    }


class GradingService:
    async def grade(
        self,
        submission_text: Optional[str],
        image_keys: List[str],
        rubric_criteria: List[Dict[str, Any]],
        context_text: Optional[str] = None,
    ) -> Dict[str, Any]:
        if not rubric_criteria:
            rubric_criteria = [{"name": "Overall", "max_points": 1, "description": "Overall correctness"}]

        content: List[Dict[str, Any]] = []
        if submission_text:
            content.append({"type": "text", "text": f"Submission:\n{submission_text}"})
        for k in image_keys or []:
            part = _image_part(k)
            if part is None:
                return _unavailable(
                    rubric_criteria,
                    "An uploaded image could not be loaded for grading. "
                    "This submission was not scored; please re-upload the image and try again.",
                )
            content.append(part)

        system = {
            "role": "system",
            "content": (
                "You are a math K-12 grader. Grade strictly by rubric. "
                "Return valid JSON matching schema: scores (per criterion with name, score, max, comment), total_score, max_score, feedback. "
                "For each criterion, cite brief evidence from the student's work in the comment. "
                "Be fair, specific, and actionable."
            ),
        }
        rubric_text = json.dumps(rubric_criteria)
        context_block = f"Curriculum context:\n{context_text}\n\n" if context_text else ""
        user_msg = {
            "role": "user",
            "content": content
            + [{"type": "text", "text": f"{context_block}Rubric:\n{rubric_text}\nReturn JSON only."}],
        }
        messages = [system, user_msg]
        try:
            result = await llm_client.grade_with_vision(messages, model=settings.LLM_MODEL_GRADE)
        except Exception as e:
            return _unavailable(
                rubric_criteria,
                (
                    "Automated grading is temporarily unavailable: "
                    f"{str(e)[:240]}. This submission was not scored; please try again."
                ),
            )

        scores = result.get("scores")
        if not isinstance(scores, list):
            raise ValueError("Invalid grading result")

        # Server-side normalization: clamp per-criterion scores and
        # recompute totals from the rubric (never trust LLM totals).
        rubric_max = {
            str(c.get("name")): float(c.get("max_points", 1) or 1)
            for c in rubric_criteria
        }
        normalized = []
        total = 0.0
        for entry in scores:
            if not isinstance(entry, dict):
                continue
            name = str(entry.get("name") or "Overall")
            cap = rubric_max.get(name, float(entry.get("max", 1) or 1))
            try:
                raw = float(entry.get("score", 0) or 0)
            except (TypeError, ValueError):
                raw = 0.0
            value = max(0.0, min(raw, cap))
            total += value
            normalized.append(
                {
                    "name": name,
                    "score": value,
                    "max": cap,
                    "comment": str(entry.get("comment") or ""),
                }
            )

        return {
            "scores": normalized,
            "total_score": total,
            "max_score": sum(rubric_max.values()) or 1,
            "feedback": str(result.get("feedback") or ""),
            "graded_by": "llm",
        }


grading_service = GradingService()


# Few-shot enhancement (loaded for future prompt use; not yet wired in).
try:
    from app.services.fewshot import FEWSHOT_EXAMPLES
except Exception:
    FEWSHOT_EXAMPLES = []
