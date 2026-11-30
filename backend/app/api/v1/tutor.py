from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field
from typing import Optional
import json

from app.core.config import settings
from app.core.security import get_current_user
from app.core.rate_limit import rate_limit
from app.services.llm import llm_client
from app.services.session import session_service

router = APIRouter()

SYSTEM_PROMPT = (
    "You are a patient Socratic math tutor for K-12 students. "
    "Never give the final answer first. Ask one guiding question at a time, "
    "build on the student's last response, and keep each turn under 120 words. "
    "If the student asks for the answer, guide them to derive it themselves."
)


class ChatReq(BaseModel):
    model_config = ConfigDict()

    message: str = Field(min_length=1)
    session_id: Optional[str] = None


@router.post("/chat")
@rate_limit(max_requests=30, window_seconds=60)
async def chat(req: ChatReq, request: Request, user=Depends(get_current_user)):
    sid = req.session_id or user.get("sub") or "anon"
    key = f"tutor:{sid}"
    history = session_service.get(key) or []
    history.append({"role": "user", "content": req.message})
    session_service.set(key, history[-10:], ttl=3600)

    messages = [{"role": "system", "content": SYSTEM_PROMPT}] + history[-10:]

    async def gen():
        assistant_text = ""
        try:
            async for token in llm_client.stream_chat(
                messages, model=settings.LLM_MODEL_TUTOR
            ):
                assistant_text += token
                yield f"data: {json.dumps({'token': token})}\n\n"
        except Exception:
            assistant_text = (
                "I cannot reach the tutor right now. Please try again in a moment. "
                "Meanwhile, what information do you already have from the problem?"
            )
            yield f"data: {json.dumps({'token': assistant_text})}\n\n"

        session_service.set(
            key,
            (history + [{"role": "assistant", "content": assistant_text}])[-10:],
            ttl=3600,
        )
        yield "data: [DONE]\n\n"

    return StreamingResponse(gen(), media_type="text/event-stream")
