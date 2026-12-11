import json

from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel, ConfigDict

from app.core.db import get_db
from app.core.security import get_current_user
from app.services.ingestion import ingestion_service
from app.services.retrieval import retrieval_service
from app.models.knowledge import KnowledgeChunk
from app.services.curriculum import CURRICULUM_SEED
from app.services.prereq_graph import seed_topics_and_prerequisites
from app.services.embeddings import embedding_service
from app.schemas.pagination import PaginationParams

router = APIRouter()

_MAX_INGEST_BYTES = 5 * 1024 * 1024


def _usable_embedding(emb) -> bool:
    return bool(emb) and len(emb) == 1536 and any(x != 0 for x in emb)


@router.post("/ingest")
async def ingest(file: UploadFile = File(...), db: Session = Depends(get_db), user=Depends(get_current_user)):
    content = await file.read()
    if len(content) > _MAX_INGEST_BYTES:
        raise HTTPException(status_code=413, detail="File too large (max 5 MB)")
    text = ingestion_service.extract_text(file.filename, content)
    if not text:
        raise HTTPException(status_code=400, detail="Could not extract text")
    chunks = ingestion_service.chunk_text(text)
    embeddings = embedding_service.embed_batch(chunks)
    count = 0
    for c, emb in zip(chunks, embeddings):
        embedding = emb if _usable_embedding(emb) else None
        db.add(
            KnowledgeChunk(
                source=file.filename,
                content=c,
                embedding=embedding,
                metadata_=json.dumps({"source_file": file.filename}),
            )
        )
        count += 1
    db.commit()
    return {"status": "ingested", "chunks": count}


@router.post("/seed")
def seed(db: Session = Depends(get_db), user=Depends(get_current_user)):
    count = 0
    for item in CURRICULUM_SEED:
        exists = (
            db.query(KnowledgeChunk)
            .filter(
                KnowledgeChunk.source == item["source"],
                KnowledgeChunk.content == item["content"],
            )
            .first()
        )
        if exists:
            continue
        emb = embedding_service.embed_text(item["content"])
        embedding = emb if _usable_embedding(emb) else None
        db.add(
            KnowledgeChunk(
                source=item["source"],
                content=item["content"],
                embedding=embedding,
                metadata_=json.dumps(item.get("metadata", {})),
            )
        )
        count += 1
    db.commit()
    # Seed topics + prerequisite graph alongside chunks (idempotent).
    graph = seed_topics_and_prerequisites(db)
    return {"status": "seeded", "chunks": count, **graph}


class SearchReq(BaseModel):
    model_config = ConfigDict()
    query: str
    k: int = 5


@router.get("/chunks")
def list_chunks(page: PaginationParams = Depends(), db: Session = Depends(get_db), user=Depends(get_current_user)):
    q = db.query(KnowledgeChunk).order_by(KnowledgeChunk.id.desc())
    total = q.count()
    items = q.offset(page.offset).limit(page.limit).all()
    return {"items": [{"id": str(r.id), "source": r.source, "content": r.content[:200]} for r in items], "total": total, "limit": page.limit, "offset": page.offset}


@router.get("/search")
def search(q: str = "", k: int = Query(5, ge=1, le=20), db: Session = Depends(get_db), user=Depends(get_current_user)):
    if q:
        emb = embedding_service.embed_text(q)
        if _usable_embedding(emb):
            results = retrieval_service.search(db, emb, k=k)
            return results
    rows = db.query(KnowledgeChunk).filter(KnowledgeChunk.content.contains(q) if q else True).limit(k).all()
    return [{"id": str(r.id), "source": r.source, "content": r.content[:200]} for r in rows]
