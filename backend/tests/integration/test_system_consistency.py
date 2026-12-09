"""
Targeted consistency and boundary tests for the INFONET API.

Verifies:
1. Consistency across summary counts, graph counts, people directory, and data-quality.
2. Pagination boundaries (limit 1, 500, 0, 501; offset 0, -1, 1000).
3. Missing entity 404 behavior.
4. Database-unavailable 503 behavior on data endpoints.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from infonet_api.app import app
from infonet_api.config import get_cached_settings
from infonet_api.db.neo4j import init_driver, close_driver, verify_connectivity
import infonet_api.db.neo4j as db_neo4j


@pytest.fixture
def live_client():
    settings = get_cached_settings()
    init_driver(settings)
    if not verify_connectivity(settings):
        close_driver()
        pytest.skip("Local Neo4j database is not available for integration testing.")
    with TestClient(app) as client:
        yield client
    close_driver()


def test_consistency_summary_and_graph(live_client):
    """Summary counts must match live graph counts and breakdown."""
    summary_res = live_client.get("/api/v1/summary")
    assert summary_res.status_code == 200
    summary = summary_res.json()

    graph_res = live_client.get("/api/v1/graph")
    assert graph_res.status_code == 200
    graph = graph_res.json()

    # Total counts match
    institution_count = int(summary.get("institution") is not None)
    total_nodes = (
        summary["counts"]["people"] + summary["counts"]["laboratories"] + summary["counts"]["programs"]
        + summary["counts"].get("facilities", 0) + summary["counts"].get("specializations", 0)
        + summary["department_count"] + institution_count
    )
    assert total_nodes == len(graph["nodes"]) == 81 + institution_count
    assert graph["meta"]["node_count"] == len(graph["nodes"])

    total_rels = summary["counts"]["relationships"]
    assert total_rels == len(graph["edges"]) == 81 + institution_count
    assert graph["meta"]["edge_count"] == len(graph["edges"])

    # Breakdown matches
    assert summary["counts"]["people"] == 59
    assert summary["counts"]["faculty"] == 47
    assert summary["counts"]["support_staff"] == 12
    assert summary["counts"]["laboratories"] == 14
    assert summary["counts"]["programs"] == 7
    assert summary["data_status"]["relationships_user_confirmed"] == 1
    assert summary["data_status"]["relationships_inferred"] == 80
    assert summary["counts_scope"] == "institution_wide"
    assert summary["department"]["id"] == "DEPT-9d979a8ef1d6"
    assert len(summary["departments"]) == 1
    institution_links = [edge["data"] for edge in graph["edges"] if edge["data"]["type"] == "INSTITUTION_HAS_DEPARTMENT"]
    assert len(institution_links) == institution_count


def test_consistency_node_and_edge_types(live_client):
    """Only approved entity and relationship types exist in the live graph."""
    res = live_client.get("/api/v1/graph")
    assert res.status_code == 200
    graph = res.json()

    node_types = {n["data"]["type"] for n in graph["nodes"]}
    migrated = "Institution" in node_types
    assert node_types == ({"Department", "Person", "Laboratory", "Program", "Institution"} if migrated else {"Department", "Person", "Laboratory", "Program"})

    edge_types = {e["data"]["type"] for e in graph["edges"]}
    expected_edge_types = {"AFFILIATED_WITH", "HAS_LABORATORY", "OFFERS_PROGRAM", "IS_HOD_OF"}
    if migrated:
        expected_edge_types.add("INSTITUTION_HAS_DEPARTMENT")
    assert edge_types == expected_edge_types

    # Count by type
    type_counts = {}
    for n in graph["nodes"]:
        t = n["data"]["type"]
        type_counts[t] = type_counts.get(t, 0) + 1
    expected_node_counts = {"Department": 1, "Person": 59, "Laboratory": 14, "Program": 7}
    if migrated:
        expected_node_counts["Institution"] = 1
    assert type_counts == expected_node_counts

    rel_counts = {}
    for e in graph["edges"]:
        t = e["data"]["type"]
        rel_counts[t] = rel_counts.get(t, 0) + 1
    expected_rel_counts = {"AFFILIATED_WITH": 59, "HAS_LABORATORY": 14, "OFFERS_PROGRAM": 7, "IS_HOD_OF": 1}
    if migrated:
        expected_rel_counts["INSTITUTION_HAS_DEPARTMENT"] = 1
    assert rel_counts == expected_rel_counts


def test_consistency_data_quality_endpoint(live_client):
    """Current HOD stays confirmed; only the distinct review findings remain open."""
    res = live_client.get("/api/v1/data-quality")
    assert res.status_code == 200
    dq = res.json()
    assert dq["total"] == 4

    items_by_kind = {item["kind"]: item for item in dq["items"]}
    assert set(items_by_kind) == {"conflict", "provenance_gap", "relationship_review", "summary_vs_table"}
    assert items_by_kind["conflict"]["id"] == "DQI-02:PROG-CONFLICT-001"
    assert items_by_kind["conflict"]["details"]["conflicting_entity_ids"] == [
        "DERIVED-PROG-6a45904664ab",
        "DERIVED-PROG-727a0dbda979",
    ]
    assert items_by_kind["provenance_gap"]["entity_refs"] == ["DERIVED-PROG-678c024735fc"]
    accepted_affiliations = sum(
        1 for edge in live_client.get("/api/v1/graph").json()["edges"]
        if edge["data"]["type"] == "AFFILIATED_WITH"
        and edge["data"].get("provenance", {}).get("source_acceptance_status") == "accepted_official_source"
    )
    assert accepted_affiliations in {0, 59}
    assert items_by_kind["relationship_review"]["details"]["relationships_needing_review"] == 80 - accepted_affiliations
    assert items_by_kind["relationship_review"]["details"]["relationships_user_confirmed"] == 1
    assert "DERIVED-PROG-6a45904664ab" in items_by_kind["summary_vs_table"]["entity_refs"]


def test_pagination_boundaries(live_client):
    """Test limit and offset valid boundaries and invalid error envelopes."""
    # Valid limit=1
    res = live_client.get("/api/v1/people?limit=1")
    assert res.status_code == 200
    data = res.json()
    assert len(data["items"]) == 1
    assert data["total"] == 59
    assert data["limit"] == 1

    # Valid limit=500
    res = live_client.get("/api/v1/people?limit=500")
    assert res.status_code == 200
    data = res.json()
    assert len(data["items"]) == 59
    assert data["limit"] == 500

    # Invalid limit=0 -> 422
    res = live_client.get("/api/v1/people?limit=0")
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "INVALID_PARAMETER"

    # Invalid limit=501 -> 422
    res = live_client.get("/api/v1/people?limit=501")
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "INVALID_PARAMETER"

    # Valid offset=0
    res = live_client.get("/api/v1/people?offset=0")
    assert res.status_code == 200

    # Invalid offset=-1 -> 422
    res = live_client.get("/api/v1/people?offset=-1")
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "INVALID_PARAMETER"

    # Offset beyond total -> returns empty list with total=59
    res = live_client.get("/api/v1/people?offset=1000")
    assert res.status_code == 200
    data = res.json()
    assert data["items"] == []
    assert data["total"] == 59


def test_missing_entity_404(live_client):
    """Querying an unknown entity ID returns 404 NOT_FOUND."""
    res = live_client.get("/api/v1/entities/NON-EXISTENT-ENTITY-ID-999")
    assert res.status_code == 404
    data = res.json()
    assert data["error"]["code"] == "NOT_FOUND"
    assert data["error"]["details"]["id"] == "NON-EXISTENT-ENTITY-ID-999"


def test_database_unavailable_returns_503(client):
    """When DB is unavailable, data endpoints return 503 DATABASE_UNAVAILABLE."""
    db_neo4j._driver = None  # Force database unavailable

    for endpoint in ("/api/v1/summary", "/api/v1/about", "/api/v1/people", "/api/v1/laboratories", "/api/v1/programs", "/api/v1/entities/DEPT-9d979a8ef1d6", "/api/v1/graph", "/api/v1/data-quality"):
        res = client.get(endpoint)
        assert res.status_code == 503, f"{endpoint} expected 503 but got {res.status_code}"
        data = res.json()
        assert data["error"]["code"] == "DATABASE_UNAVAILABLE"
