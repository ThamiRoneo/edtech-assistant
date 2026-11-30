import json
from typing import Any, Dict, List, Optional

try:
    import httpx
    from openai import OpenAI
except Exception:
    httpx = None
    OpenAI = None

from app.core.config import settings


class LLMClient:
    def __init__(self):
        self.client = None
        if OpenAI and settings.OPENAI_API_KEY:
            try:
                self.client = OpenAI(api_key=settings.OPENAI_API_KEY, base_url=settings.OPENAI_API_BASE)
            except Exception:
                self.client = None
        self.timeout = httpx.Timeout(60.0, connect=10.0) if httpx else None

    async def chat_json(self, messages: List[Dict[str, Any]], model: Optional[str] = None, temperature: float = 0.2) -> Dict[str, Any]:
        if not self.client:
            raise RuntimeError("LLM client not configured")
        model = model or settings.LLM_MODEL_GRADE
        resp = self.client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature,
            response_format={"type": "json_object"},
        )
        content = resp.choices[0].message.content or "{}"
        return json.loads(content)

    async def grade_with_vision(self, messages: List[Dict[str, Any]], model: Optional[str] = None) -> Dict[str, Any]:
        if not self.client:
            raise RuntimeError("LLM client not configured")
        model = model or settings.LLM_MODEL_GRADE
        resp = self.client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=0.1,
            response_format={"type": "json_object"},
        )
        content = resp.choices[0].message.content or "{}"
        return json.loads(content)

    async def stream_chat(
        self,
        messages: List[Dict[str, Any]],
        model: Optional[str] = None,
        temperature: float = 0.4,
    ):
        if not httpx or not settings.OPENAI_API_KEY:
            raise RuntimeError("LLM client not configured")
        model = model or settings.LLM_MODEL_TUTOR
        url = f"{settings.OPENAI_API_BASE.rstrip('/')}/chat/completions"
        headers = {
            "Authorization": f"Bearer {settings.OPENAI_API_KEY}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "stream": True,
        }
        async with httpx.AsyncClient(timeout=httpx.Timeout(60.0, connect=10.0)) as client:
            async with client.stream("POST", url, headers=headers, json=payload) as resp:
                if resp.status_code >= 400:
                    body = await resp.aread()
                    raise RuntimeError(f"LLM stream failed: {resp.status_code} {body[:200]!r}")
                async for line in resp.aiter_lines():
                    if not line.startswith("data: "):
                        continue
                    data = line.removeprefix("data: ").strip()
                    if data == "[DONE]":
                        break
                    try:
                        chunk = json.loads(data)
                    except json.JSONDecodeError:
                        continue
                    choices = chunk.get("choices") or []
                    if not choices:
                        continue
                    delta = choices[0].get("delta") or {}
                    token = delta.get("content") or ""
                    if token:
                        yield token


llm_client = LLMClient()
