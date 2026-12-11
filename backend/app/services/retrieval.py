from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import List, Dict, Any


def _is_usable_embedding(embedding: List[float]) -> bool:
    return bool(embedding) and len(embedding) == 1536 and any(x != 0 for x in embedding)


def _vector_literal(embedding: List[float]) -> str:
    return "[" + ",".join(repr(float(x)) for x in embedding) + "]"


class RetrievalService:
    def search(self, db: Session, query_embedding: List[float], k: int = 5) -> List[Dict[str, Any]]:
        if not _is_usable_embedding(query_embedding):
            return []
        k = max(1, min(int(k or 5), 20))
        # pgvector cosine similarity. The vector is passed as a formatted
        # literal string, which psycopg/pgvector accept reliably.
        q = text(
            """
            SELECT id, source, content, metadata, 1 - (embedding <=> :emb) as score
            FROM knowledge_chunks
            WHERE embedding IS NOT NULL
            ORDER BY embedding <=> :emb
            LIMIT :k
            """
        )
        literal = _vector_literal(query_embedding)
        res = db.execute(q, {"emb": literal, "k": k})
        rows = []
        for r in res:
            rows.append(
                {
                    "id": str(r.id),
                    "source": r.source,
                    "content": r.content,
                    "metadata": r.metadata,
                    "score": float(r.score),
                }
            )
        return rows


retrieval_service = RetrievalService()
