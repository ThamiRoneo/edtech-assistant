"""Prerequisite-graph helpers for topics (Gap 2).

Pure helpers (adjacency dicts / score maps) are unit-testable without a DB;
DB wrappers resolve TopicPrerequisite edges and per-user mastery readiness.
"""

from typing import Dict, Iterable, List, Optional, Sequence, Set

from sqlalchemy.orm import Session

from app.models.mastery import Mastery
from app.models.prerequisite import TopicPrerequisite
from app.models.topic import Topic
from app.services.curriculum import PREREQUISITE_EDGES, TOPIC_SEED

MASTERED_THRESHOLD = 0.75


# --------------------------------------------------------------------------
# Pure graph helpers
# --------------------------------------------------------------------------

def normalize_name(name: Optional[str]) -> str:
    return (name or "").strip().lower()


def seed_adjacency() -> Dict[str, List[str]]:
    """topic name -> direct prerequisite names, from the curriculum seed."""
    return {
        normalize_name(topic): [normalize_name(p) for p in prereqs]
        for topic, prereqs in PREREQUISITE_EDGES.items()
    }


def transitive_prerequisites(
    adjacency: Dict[str, List[str]], topic_name: str
) -> List[str]:
    """All prerequisites of `topic_name` (transitive), nearest-first.

    Cycle-safe: visited topics are never revisited.
    """
    start = normalize_name(topic_name)
    ordered: List[str] = []
    seen: Set[str] = {start}
    frontier = list(adjacency.get(start, []))
    while frontier:
        nxt: List[str] = []
        for name in frontier:
            key = normalize_name(name)
            if key in seen:
                continue
            seen.add(key)
            ordered.append(key)
            nxt.extend(adjacency.get(key, []))
        frontier = nxt
    return ordered


def find_cycle(adjacency: Dict[str, List[str]]) -> Optional[List[str]]:
    """Return one cycle (list of names) if the graph has a cycle, else None."""
    WHITE, GRAY, BLACK = 0, 1, 2
    color: Dict[str, int] = {}
    stack: List[str] = []

    def visit(node: str) -> Optional[List[str]]:
        color[node] = GRAY
        stack.append(node)
        for dep in adjacency.get(node, []):
            dep_key = normalize_name(dep)
            if color.get(dep_key, WHITE) == GRAY:
                idx = stack.index(dep_key) if dep_key in stack else 0
                return stack[idx:] + [dep_key]
            if color.get(dep_key, WHITE) == WHITE:
                found = visit(dep_key)
                if found:
                    return found
        stack.pop()
        color[node] = BLACK
        return None

    for node in list(adjacency.keys()):
        if color.get(node, WHITE) == WHITE:
            found = visit(normalize_name(node))
            if found:
                return found
    return None


def edge_would_create_cycle(
    adjacency: Dict[str, List[str]], topic_name: str, prerequisite_name: str
) -> bool:
    """True if adding topic -> prerequisite would create a cycle (or self-loop)."""
    topic = normalize_name(topic_name)
    prereq = normalize_name(prerequisite_name)
    if topic == prereq:
        return True
    # A cycle appears iff `topic` is already a prerequisite of `prereq`.
    return topic in transitive_prerequisites(adjacency, prereq)


def readiness_from_scores(
    prereq_names: Sequence[str],
    score_by_name: Dict[str, Optional[float]],
    mastered_threshold: float = MASTERED_THRESHOLD,
) -> Dict[str, object]:
    """Pure readiness computation from a {topic name: mastery score} map."""
    prerequisites = [normalize_name(n) for n in prereq_names]
    missing = [
        name
        for name in prerequisites
        if (score_by_name.get(name) or 0.0) < mastered_threshold
    ]
    return {
        "prerequisites": prerequisites,
        "missing_prerequisites": missing,
        "ready": not missing,
    }


# --------------------------------------------------------------------------
# DB helpers
# --------------------------------------------------------------------------

def seed_topics_and_prerequisites(db: Session) -> Dict[str, int]:
    """Idempotently create seed topics and prerequisite edges. Returns counts
    of rows created in this call: {"topics": n, "prerequisites": m}."""
    adjacency = seed_adjacency()
    cycle = find_cycle(adjacency)
    if cycle:
        raise ValueError(f"Prerequisite seed contains a cycle: {' -> '.join(cycle)}")

    topics_by_name: Dict[str, Topic] = {}
    topics_created = 0
    for item in TOPIC_SEED + [
        {"name": p, "grade_level": "K-12"}
        for prereqs in PREREQUISITE_EDGES.values()
        for p in prereqs
        if normalize_name(p) not in {normalize_name(t["name"]) for t in TOPIC_SEED}
    ]:
        name = item["name"]
        existing = db.query(Topic).filter(Topic.name == name).first()
        if existing:
            topics_by_name[normalize_name(name)] = existing
            continue
        topic = Topic(name=name, grade_level=item.get("grade_level", "K-12"))
        db.add(topic)
        db.flush()
        topics_by_name[normalize_name(name)] = topic
        topics_created += 1

    prereqs_created = 0
    for topic_name, prereq_names in PREREQUISITE_EDGES.items():
        topic = topics_by_name.get(normalize_name(topic_name))
        if not topic:
            continue
        for prereq_name in prereq_names:
            prereq = topics_by_name.get(normalize_name(prereq_name))
            if not prereq:
                continue
            exists = (
                db.query(TopicPrerequisite)
                .filter(
                    TopicPrerequisite.topic_id == topic.id,
                    TopicPrerequisite.prerequisite_topic_id == prereq.id,
                )
                .first()
            )
            if exists:
                continue
            db.add(
                TopicPrerequisite(
                    topic_id=topic.id, prerequisite_topic_id=prereq.id
                )
            )
            prereqs_created += 1
    db.commit()
    return {"topics": topics_created, "prerequisites": prereqs_created}


def direct_prerequisites(db: Session, topic_id) -> List[Topic]:
    rows = (
        db.query(Topic)
        .join(
            TopicPrerequisite,
            TopicPrerequisite.prerequisite_topic_id == Topic.id,
        )
        .filter(TopicPrerequisite.topic_id == topic_id)
        .order_by(Topic.name.asc())
        .all()
    )
    return rows


def direct_dependents(db: Session, topic_id) -> List[Topic]:
    rows = (
        db.query(Topic)
        .join(TopicPrerequisite, TopicPrerequisite.topic_id == Topic.id)
        .filter(TopicPrerequisite.prerequisite_topic_id == topic_id)
        .order_by(Topic.name.asc())
        .all()
    )
    return rows


def _adjacency_by_id(db: Session) -> Dict[str, List[str]]:
    """topic id (str) -> prerequisite ids (str), for traversal helpers."""
    adjacency: Dict[str, List[str]] = {}
    for edge in db.query(TopicPrerequisite).all():
        adjacency.setdefault(str(edge.topic_id), []).append(
            str(edge.prerequisite_topic_id)
        )
    return adjacency


def all_prerequisite_ids(db: Session, topic_id) -> List[str]:
    """Transitive prerequisite topic ids (nearest-first), cycle-safe."""
    adjacency = _adjacency_by_id(db)
    ordered: List[str] = []
    seen = {str(topic_id)}
    frontier = list(adjacency.get(str(topic_id), []))
    while frontier:
        nxt: List[str] = []
        for tid in frontier:
            if tid in seen:
                continue
            seen.add(tid)
            ordered.append(tid)
            nxt.extend(adjacency.get(tid, []))
        frontier = nxt
    return ordered


def mastery_score_map(db: Session, user_id) -> Dict[str, float]:
    rows = (
        db.query(Mastery.topic_id, Mastery.score)
        .filter(Mastery.user_id == user_id)
        .all()
    )
    return {str(tid): (score or 0.0) for tid, score in rows}


def readiness_for_topic(
    db: Session, user_id, topic_id, mastered_threshold: float = MASTERED_THRESHOLD
) -> Dict[str, object]:
    """Readiness for one topic/user: direct+transitive prereqs with scores."""
    prereq_ids = all_prerequisite_ids(db, topic_id)
    if not prereq_ids:
        return {
            "prerequisites": [],
            "missing_prerequisites": [],
            "ready": True,
        }
    by_id = {
        str(t.id): t
        for t in db.query(Topic).filter(Topic.id.in_(prereq_ids)).all()
    }
    scores = mastery_score_map(db, user_id)
    prerequisites = []
    missing = []
    for tid in prereq_ids:
        topic = by_id.get(tid)
        if not topic:
            continue
        score = scores.get(tid, 0.0)
        entry = {
            "topic_id": tid,
            "name": topic.name,
            "score": score,
            "mastered": score >= mastered_threshold,
        }
        prerequisites.append(entry)
        if not entry["mastered"]:
            missing.append(entry)
    return {
        "prerequisites": prerequisites,
        "missing_prerequisites": missing,
        "ready": not missing,
    }


def annotate_readiness(
    db: Session, user_id, topic_ids: Iterable, mastered_threshold: float = MASTERED_THRESHOLD
) -> Dict[str, Dict[str, object]]:
    """Batch readiness: {str(topic_id): readiness} for the given topics."""
    return {
        str(tid): readiness_for_topic(db, user_id, tid, mastered_threshold)
        for tid in topic_ids
    }
