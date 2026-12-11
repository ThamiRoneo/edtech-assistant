"""Gap 2 prerequisite graph: pure helpers + seed integrity (no DB needed)."""

from app.services.curriculum import PREREQUISITE_EDGES, TOPIC_SEED
from app.services.prereq_graph import (
    edge_would_create_cycle,
    find_cycle,
    readiness_from_scores,
    seed_adjacency,
    transitive_prerequisites,
)


def test_seed_topics_cover_all_edge_endpoints():
    topic_names = {t["name"].lower() for t in TOPIC_SEED}
    for topic, prereqs in PREREQUISITE_EDGES.items():
        assert topic.lower() in topic_names
        for prereq in prereqs:
            assert prereq.lower() in topic_names


def test_seed_graph_is_acyclic():
    assert find_cycle(seed_adjacency()) is None


def test_no_self_prerequisites_in_seed():
    for topic, prereqs in PREREQUISITE_EDGES.items():
        assert topic.lower() not in [p.lower() for p in prereqs]


def test_transitive_prerequisites_percentages():
    # percentages -> fractions, ratios; ratios -> fractions (deduped)
    result = transitive_prerequisites(seed_adjacency(), "percentages")
    assert result == ["fractions", "ratios"]


def test_transitive_prerequisites_graphs():
    assert transitive_prerequisites(seed_adjacency(), "graphs") == ["algebra", "fractions"]


def test_transitive_prerequisites_entry_topic_empty():
    assert transitive_prerequisites(seed_adjacency(), "fractions") == []
    assert transitive_prerequisites(seed_adjacency(), "geometry") == []


def test_transitive_prerequisites_cycle_safe():
    cyclic = {"a": ["b"], "b": ["a"]}
    assert transitive_prerequisites(cyclic, "a") == ["b"]


def test_find_cycle_detects_cycle():
    cyclic = {"a": ["b"], "b": ["c"], "c": ["a"]}
    found = find_cycle(cyclic)
    assert found is not None
    assert "a" in found


def test_edge_would_create_cycle():
    adjacency = seed_adjacency()
    # fractions depending on percentages would cycle (percentages -> fractions)
    assert edge_would_create_cycle(adjacency, "fractions", "percentages") is True
    # ratios depending on percentages would cycle (percentages -> ratios)
    assert edge_would_create_cycle(adjacency, "ratios", "percentages") is True
    # geometry depending on fractions is safe
    assert edge_would_create_cycle(adjacency, "geometry", "fractions") is False
    # self-loop always rejected
    assert edge_would_create_cycle(adjacency, "fractions", "fractions") is True


def test_readiness_missing_and_ready():
    scores = {"fractions": 0.9, "ratios": 0.4}
    result = readiness_from_scores(["fractions", "ratios"], scores)
    assert result["prerequisites"] == ["fractions", "ratios"]
    assert result["missing_prerequisites"] == ["ratios"]
    assert result["ready"] is False

    result2 = readiness_from_scores(["fractions"], scores)
    assert result2["missing_prerequisites"] == []
    assert result2["ready"] is True


def test_readiness_no_prerequisites_is_ready():
    result = readiness_from_scores([], {})
    assert result["ready"] is True
    assert result["missing_prerequisites"] == []


def test_readiness_absent_mastery_counts_as_zero():
    result = readiness_from_scores(["fractions"], {})
    assert result["missing_prerequisites"] == ["fractions"]
    assert result["ready"] is False


def test_storage_unconfigured_presign_returns_none():
    # With no S3 credentials in the test env, presign/download are no-ops
    # (uploads endpoint then correctly returns 503). If a developer env has
    # credentials set this still holds no assertion about network calls:
    from app.services.storage import storage_service

    if not storage_service.client:
        assert storage_service.is_configured is False
        assert storage_service.generate_presigned_put("k", "image/png") is None
        assert storage_service.generate_presigned_get("k") is None
        assert storage_service.get_object_bytes("k") is None
        assert storage_service.ensure_bucket() is False


def test_build_client_kwargs_path_style():
    from types import SimpleNamespace

    from app.services.storage import build_client_kwargs

    fake = SimpleNamespace(
        S3_ACCESS_KEY="ak",
        S3_SECRET_KEY="sk",
        S3_REGION="eu-west-1",
        S3_ENDPOINT="http://minio:9000",
        S3_FORCE_PATH_STYLE=True,
    )
    kwargs = build_client_kwargs(fake)
    assert kwargs["aws_access_key_id"] == "ak"
    assert kwargs["region_name"] == "eu-west-1"
    assert kwargs["endpoint_url"] == "http://minio:9000"
    # botocore Config carries the path-style addressing style
    assert kwargs["config"].s3["addressing_style"] == "path"
