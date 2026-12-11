"""Builds curriculum context text for grading/tutor prompts.

Single entry point so grading, tutoring, and (later) assessment
generation all ground themselves in the same knowledge chunks.
"""

import json
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.models.knowledge import KnowledgeChunk
from app.models.topic import Topic
from app.services.curriculum import PREREQUISITE_EDGES
from app.services.embeddings import embedding_service
from app.services.prereq_graph import transitive_prerequisites
from app.services.retrieval import retrieval_service

_MAX_CONTEXT_CHARS = 3000


def _chunk_topic(chunk: Dict[str, Any]) -> Optional[str]:
    raw = chunk.get("metadata")
    if not raw:
        return None
    try:
        data = json.loads(raw) if isinstance(raw, str) else raw
    except Exception:
        return None
    topic = data.get("topic") if isinstance(data, dict) else None
    return str(topic).lower() if topic else None


def _format(chunks: list[Dict[str, Any]]) -> str:
    parts = []
    total = 0
    for c in chunks:
        entry = f"[{c.get('source') or 'curriculum'}] {c.get('content') or ''}".strip()
        if not entry:
            continue
        total += len(entry)
        if total > _MAX_CONTEXT_CHARS:
            break
        parts.append(entry)
    return "\n\n".join(parts)


def build_curriculum_context(
    db: Session,
    query_text: str = "",
    topic_name: Optional[str] = None,
    k: int = 4,
) -> str:
    """Return curriculum context text for a query/topic, or "" if none."""
    chunks: list[Dict[str, Any]] = []

    query = (query_text or topic_name or "").strip()
    if query:
        embedding = embedding_service.embed_text(query)
        try:
            chunks = retrieval_service.search(db, embedding, k=max(k * 2, k))
        except Exception:
            chunks = []

    if topic_name:
        wanted = topic_name.strip().lower()
        on_topic = [c for c in chunks if _chunk_topic(c) == wanted]
        if on_topic:
            chunks = on_topic

    # Prerequisite grounding: also include chunks for topics this topic
    # depends on (transitively), so grading/tutor use foundational material.
    prereq_names: list[str] = []
    if topic_name:
        try:
            topic_row = (
                db.query(Topic)
                .filter(Topic.name == topic_name.strip())
                .first()
            )
            if topic_row:
                from app.services.prereq_graph import all_prerequisite_ids

                prereq_ids = all_prerequisite_ids(db, topic_row.id)
                if prereq_ids:
                    by_id = {
                        str(t.id): t.name
                        for t in db.query(Topic)
                        .filter(Topic.id.in_(prereq_ids))
                        .all()
                    }
                    prereq_names = [by_id[i] for i in prereq_ids if i in by_id]
            if not prereq_names:
                adjacency = {
                    k.lower(): [p.lower() for p in v]
                    for k, v in PREREQUISITE_EDGES.items()
                }
                prereq_names = transitive_prerequisites(adjacency, topic_name)
        except Exception:
            prereq_names = []

    if not chunks:
        # Keyword fallback (also covers "embeddings not configured").
        needle = (topic_name or query_text or "").strip()
        if needle:
            rows = (
                db.query(KnowledgeChunk)
                .filter(KnowledgeChunk.content.contains(needle))
                .limit(k)
                .all()
            )
            chunks = [
                {"source": r.source, "content": r.content, "metadata": r.metadata_}
                for r in rows
            ]

    if prereq_names:
        seen_contents = {(c.get("content") or "") for c in chunks}
        extra: list[Dict[str, Any]] = []
        for pname in prereq_names:
            try:
                rows = (
                    db.query(KnowledgeChunk)
                    .filter(KnowledgeChunk.metadata_.contains(f'"{pname}"'))
                    .limit(2)
                    .all()
                )
            except Exception:
                rows = []
            for r in rows:
                if r.content and r.content not in seen_contents:
                    seen_contents.add(r.content)
                    extra.append(
                        {"source": r.source, "content": r.content, "metadata": r.metadata_}
                    )
        # Primary-topic chunks first; prerequisite chunks fill remaining budget
        # (the total is still capped by _format's character limit).
        chunks = chunks[:k] + extra
        return _format(chunks)

    return _format(chunks[:k])
