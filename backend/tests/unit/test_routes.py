"""
Unit tests for all API endpoints using mocked Neo4j responses.
"""

from __future__ import annotations

import re
from unittest.mock import MagicMock
from neo4j.time import Date
import pytest
from infonet_common.catalogue import RELATIONSHIP_DIRECTIONS


# ── About ─────────────────────────────────────────────────────────────

def test_about_endpoint(client, mock_driver, monkeypatch):
    """GET /api/v1/about returns scope statements and 7 known limitations."""
    import infonet_api.routers.about as about_router
    monkeypatch.setattr(about_router, "_db_available", lambda: True)
    monkeypatch.setattr(about_router, "_data_loaded", lambda db, to: True)
    monkeypatch.setattr(about_router, "execute_read_query", lambda *args, **kwargs: [])

    response = client.get("/api/v1/about")
    assert response.status_code == 200
    data = response.json()
    assert "scope" in data
    assert data["scope"]["department"] == "Computer Science & Engineering"
    assert "known_limitations" in data
    assert len(data["known_limitations"]) == 7


# ── Summary ───────────────────────────────────────────────────────────

def test_summary_endpoint(client, mock_driver, monkeypatch):
    """GET /api/v1/summary calculates counts from live DB queries."""
    import infonet_api.routers.summary as summary_router
    monkeypatch.setattr(summary_router, "_db_available", lambda: True)
    monkeypatch.setattr(summary_router, "_data_loaded", lambda db, to: True)

    def mock_query(q, parameters=None, **kwargs):
        if "RETURN d.id AS id" in q:
            return [{"id": "DEPT-9d979a8ef1d6", "name": "CSE", "description": None, "source_url": "https://sit.ac.in/cse", "people": 59, "laboratories": 14, "programs": 7}]
        if "institution_type" in q:
            return [{"id": "INST-SIT", "name": "SIT", "description": "Institute", "source_url": "https://sit.ac.in"}]
        if "MATCH (d:InfonetManaged:Entity:Department) RETURN count(d)" in q:
            return [{"cnt": 1}]
        if "MATCH (p:InfonetManaged:Entity:Person)" in q:
            return [{"total": 59, "support_staff": 12}]
        if "MATCH (l:InfonetManaged:Entity:Laboratory)" in q:
            return [{"cnt": 14}]
        if "MATCH (pr:InfonetManaged:Entity:Program)" in q:
            return [{"cnt": 7}]
        if "MATCH (a:InfonetManaged:Entity)-[r]->(b:InfonetManaged:Entity)" in q:
            return [{"total": 81, "user_confirmed": 1, "inferred": 80, "needs_review": 80}]
        if "MATCH (h:InfonetManaged:HodClaim)" in q:
            return [{"cnt": 1}]
        if "MATCH (c:InfonetManaged:ProgramConflict)" in q:
            return [{"cnt": 1}]
        return []

    monkeypatch.setattr(summary_router, "execute_read_query", mock_query)

    response = client.get("/api/v1/summary")
    assert response.status_code == 200
    data = response.json()
    assert data["department_count"] == 1
    assert data["department"]["name"] == "CSE"
    assert data["departments"][0]["counts"] == {
        "people": 59, "laboratories": 14, "programs": 7,
        "facilities": 0, "specializations": 0,
    }
    assert data["counts_scope"] == "institution_wide"
    assert data["counts"]["people"] == 59
    assert data["counts"]["faculty"] == 47
    assert data["counts"]["support_staff"] == 12
    assert data["counts"]["laboratories"] == 14
    assert data["counts"]["programs"] == 7
    assert data["counts"]["relationships"] == 81
    assert data["data_status"]["relationships_user_confirmed"] == 1
    assert data["data_status"]["relationships_inferred"] == 80
    assert data["data_status"]["relationships_needing_review"] == 80
    assert data["data_status"]["open_data_quality_items"] == 4


def test_summary_keeps_multiple_departments_distinct(client, mock_driver, monkeypatch):
    import infonet_api.routers.summary as summary_router
    monkeypatch.setattr(summary_router, "_db_available", lambda: True)
    monkeypatch.setattr(summary_router, "_data_loaded", lambda db, to: True)

    def mock_query(q, parameters=None, **kwargs):
        if "RETURN d.id AS id" in q:
            return [
                {"id": "DEPT-ECE", "name": "ECE", "people": 10, "laboratories": 2, "programs": 1},
                {"id": "DEPT-ISE", "name": "ISE", "people": 12, "laboratories": 3, "programs": 2},
            ]
        if "institution_type" in q:
            return [{"id": "INST-SIT", "name": "SIT", "description": None, "source_url": None}]
        if "MATCH (p:InfonetManaged:Entity:Person)" in q:
            return [{"total": 22, "support_staff": 2}]
        if "MATCH (l:InfonetManaged:Entity:Laboratory)" in q:
            return [{"cnt": 5}]
        if "MATCH (pr:InfonetManaged:Entity:Program)" in q:
            return [{"cnt": 3}]
        if "UNWIND" in q:
            return []
        if "MATCH (a:InfonetManaged:Entity)-[r]->(b:InfonetManaged:Entity)" in q:
            return [{"total": 4, "user_confirmed": 1, "inferred": 2, "needs_review": 2}]
        if "MATCH (h:InfonetManaged:HodClaim)" in q or "MATCH (c:InfonetManaged:ProgramConflict)" in q:
            return [{"cnt": 0}]
        return []

    monkeypatch.setattr(summary_router, "execute_read_query", mock_query)
    response = client.get("/api/v1/summary")
    assert response.status_code == 200
    data = response.json()
    assert data["department"] is None
    assert [department["name"] for department in data["departments"]] == ["ECE", "ISE"]
    assert data["counts_scope"] == "institution_wide"
    assert data["counts"]["people"] == 22


def test_organization_directory_returns_canonical_types_and_provenance(client, mock_driver, monkeypatch):
    import infonet_api.routers.directory as directory_router
    monkeypatch.setattr(directory_router, "_available", lambda: True)

    def mock_query(q, parameters=None, **kwargs):
        if "RETURN count(n) AS count" in q:
            return [{"count": 2}]
        return [
            {
                "id": "CLUB-1", "name": "Robotics Club", "canonical_type": "Club",
                "props": {
                    "id": "CLUB-1", "name": "Robotics Club", "source_domain": "clubs",
                    "source_reference": "clubs.csv", "source_observation": "Robotics Club listing",
                    "original_source_value": "Robotics Club", "verification_status": "source_observation_needs_review",
                },
            },
            {
                "id": "ORG-1", "name": "Student Forum", "canonical_type": "StudentOrganization",
                "props": {"id": "ORG-1", "name": "Student Forum", "source_domain": "clubs"},
            },
        ]

    monkeypatch.setattr(directory_router, "execute_read_query", mock_query)
    response = client.get("/api/v1/directory/Organization")
    assert response.status_code == 200
    data = response.json()
    assert [item["type"] for item in data["items"]] == ["Club", "StudentOrganization"]
    assert data["items"][0]["provenance"] == {
        "source_domain": "clubs",
        "source_reference": "clubs.csv",
        "source_observation": "Robotics Club listing",
        "original_source_value": "Robotics Club",
        "verification_status": "source_observation_needs_review",
    }
    assert "source_reference" not in data["items"][1]["provenance"]


# ── People ────────────────────────────────────────────────────────────

def test_people_endpoint(client, mock_driver, monkeypatch):
    """GET /api/v1/people returns paginated list envelope with facets."""
    import infonet_api.routers.people as people_router
    monkeypatch.setattr(people_router, "_db_available", lambda: True)
    monkeypatch.setattr(people_router, "_data_loaded", lambda db, to: True)

    mock_records = [
        {
            "id": "DERIVED-PERSON-3e943445fa58",
            "name": "Dr. R Sumathi",
            "role_title": "Professor & Head",
            "person_category": "Teaching Faculty",
            "directory_category": "Faculty",
            "resume_url": "https://sit.ac.in/resume.pdf",
            "department_id": "DEPT-9d979a8ef1d6",
            "extraction_status": "derived_from_saved_snapshot_needs_review",
            "department_link_status": "inferred_from_cse_department_page_needs_review",
            "source_url": "https://sit.ac.in",
            "source_section": "faculty",
            "source_evidence": "Dr. R. Sumathi",
            "content_hash": "abc123hash",
        }
    ]
    monkeypatch.setattr(people_router, "execute_read_query", lambda *args, **kwargs: mock_records)

    response = client.get("/api/v1/people?q=Sumathi")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert len(data["items"]) == 1
    item = data["items"][0]
    assert item["id"] == "DERIVED-PERSON-3e943445fa58"
    assert item["name"] == "Dr. R Sumathi"
    assert item["attributes"]["resume_url"] == "https://sit.ac.in/resume.pdf"
    assert "facets" in data
    assert "person_category" in data["facets"]


# ── Laboratories ──────────────────────────────────────────────────────

def test_laboratories_endpoint(client, mock_driver, monkeypatch):
    """GET /api/v1/laboratories returns laboratory directory."""
    import infonet_api.routers.laboratories as lab_router
    monkeypatch.setattr(lab_router, "_db_available", lambda: True)
    monkeypatch.setattr(lab_router, "_data_loaded", lambda db, to: True)

    mock_labs = [
        {
            "id": "LAB-001",
            "name": "Microprocessor Laboratory",
            "department_id": "DEPT-9d979a8ef1d6",
            "extraction_method": "table_extraction",
            "extraction_status": "derived_from_saved_snapshot_needs_review",
            "department_link_status": "inferred_from_cse_department_page_needs_review",
            "source_url": "https://sit.ac.in",
            "source_section": "labs",
            "content_hash": "labhash",
        }
    ]
    monkeypatch.setattr(lab_router, "execute_read_query", lambda *args, **kwargs: mock_labs)

    response = client.get("/api/v1/laboratories")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert data["items"][0]["name"] == "Microprocessor Laboratory"


# ── Programs ──────────────────────────────────────────────────────────

def test_programs_endpoint(client, mock_driver, monkeypatch):
    """GET /api/v1/programs supports level filtering and conflict visibility."""
    import infonet_api.routers.programs as prog_router
    monkeypatch.setattr(prog_router, "_db_available", lambda: True)
    monkeypatch.setattr(prog_router, "_data_loaded", lambda db, to: True)

    mock_progs = [
        {
            "id": "DERIVED-PROG-727a0dbda979",
            "name": "B.E. Computer Science and Engineering (Evening)",
            "level": "UG",
            "intake": "18",
            "intake_count": 18,
            "duration": "3 years",
            "department_id": "DEPT-9d979a8ef1d6",
            "conflict_group": "PROG-CONFLICT-001",
            "extraction_method": "table_extraction",
            "extraction_status": "derived_from_saved_snapshot_needs_review",
            "department_link_status": "inferred_from_cse_department_page_needs_review",
            "source_url": "https://sit.ac.in",
            "source_section": "programs",
            "source_evidence": "B.E. Evening",
            "content_hash": "prog_hash",
        }
    ]
    monkeypatch.setattr(prog_router, "execute_read_query", lambda *args, **kwargs: mock_progs)

    response = client.get("/api/v1/programs?level=UG")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    item = data["items"][0]
    assert item["attributes"]["conflict_group"] == "PROG-CONFLICT-001"
    assert item["conflict"] is not None
    assert item["conflict"]["id"] == "PROG-CONFLICT-001"


# ── Entity Detail ─────────────────────────────────────────────────────

def test_entity_detail_404(client, mock_driver, monkeypatch):
    """GET /api/v1/entities/{unknown_id} returns 404 NOT_FOUND."""
    import infonet_api.routers.entities as entities_router
    monkeypatch.setattr(entities_router, "_db_available", lambda: True)
    monkeypatch.setattr(entities_router, "_data_loaded", lambda db, to: True)
    monkeypatch.setattr(entities_router, "execute_read_query", lambda *args, **kwargs: [])

    response = client.get("/api/v1/entities/NON-EXISTENT-ID")
    assert response.status_code == 404
    data = response.json()
    assert data["error"]["code"] == "NOT_FOUND"


def test_entity_detail_person_with_hod(client, mock_driver, monkeypatch):
    """Dr. R. Sumathi entity detail includes IS_HOD_OF and HodClaim observation."""
    import infonet_api.routers.entities as entities_router
    monkeypatch.setattr(entities_router, "_db_available", lambda: True)
    monkeypatch.setattr(entities_router, "_data_loaded", lambda db, to: True)

    def mock_query(q, parameters=None, **kwargs):
        if "MATCH (n:InfonetManaged:Entity {id: $id})" in q and "labels(n)" in q:
            return [{
                "props": {
                    "id": "DERIVED-PERSON-3e943445fa58",
                    "name": "Dr. R Sumathi",
                    "role_title": "Professor & Head",
                    "person_category": "Teaching Faculty",
                    "directory_category": "Faculty",
                    "resume_url": "https://sit.ac.in/resume.pdf",
                    "department_id": "DEPT-9d979a8ef1d6",
                    "extraction_status": "derived_from_saved_snapshot_needs_review",
                    "department_link_status": "inferred_from_cse_department_page_needs_review",
                    "source_url": "https://sit.ac.in",
                    "source_section": "faculty",
                    "source_evidence": "Dr. R. Sumathi",
                    "content_hash": "hash_sumathi",
                },
                "labels": ["InfonetManaged", "Entity", "Person"],
            }]
        if "MATCH (n:InfonetManaged:Entity {id: $id})-[r]-(m:InfonetManaged:Entity)" in q:
            return [
                {
                    "rel_type": "AFFILIATED_WITH",
                    "is_outgoing": True,
                    "related_id": "DEPT-9d979a8ef1d6",
                    "related_name": "Computer Science & Engineering",
                    "related_type": "Department",
                    "rel_props": {
                        "confidence_status": "inferred_from_cse_department_page_needs_review",
                        "source_url": "https://sit.ac.in",
                        "source_acceptance_status": "accepted_official_source",
                        "review_status": "not_required",
                        "legacy_confidence_status": "inferred_from_cse_department_page_needs_review",
                    },
                },
                {
                    "rel_type": "IS_HOD_OF",
                    "is_outgoing": True,
                    "related_id": "DEPT-9d979a8ef1d6",
                    "related_name": "Computer Science & Engineering",
                    "related_type": "Department",
                    "rel_props": {
                        "confirmation_source": "user_confirmed",
                        "confirmed_on": "2026-10-26",
                        "independent_source_verified": False,
                    },
                },
            ]
        if "MATCH (h:InfonetManaged:HodClaim)" in q:
            return [{
                "props": {
                    "id": "HOD-CLAIM-001",
                    "claim_status": "unverified_source_claim",
                    "person_name": "Dr. R Sumathi",
                    "role_title": "Head of Department",
                    "source_evidence": "Brochure text",
                    "source_url": "https://sit.ac.in",
                }
            }]
        return []

    monkeypatch.setattr(entities_router, "execute_read_query", mock_query)

    response = client.get("/api/v1/entities/DERIVED-PERSON-3e943445fa58")
    assert response.status_code == 200
    data = response.json()
    assert data["entity"]["name"] == "Dr. R Sumathi"
    assert data["entity"]["type"] == "Person"

    # Verify IS_HOD_OF relationship
    assert len(data["related"]["is_hod_of"]) == 1
    affiliation = data["related"]["affiliated_with"][0]
    assert affiliation["provenance"]["source_acceptance_status"] == "accepted_official_source"
    assert affiliation["provenance"]["review_status"] == "not_required"
    assert affiliation["provenance"]["legacy_confidence_status"] == "inferred_from_cse_department_page_needs_review"
    hod_rel = data["related"]["is_hod_of"][0]
    assert hod_rel["direction"] == "outgoing"
    assert hod_rel["status_code"] == "user_confirmed_assertion"
    assert hod_rel["confirmation_source"] == "user_confirmed"
    assert hod_rel["confirmed_on"] == "2026-10-26"
    assert hod_rel["independent_source_verified"] is False

    # Verify HodClaim observation is unverified
    assert len(data["observations"]) == 1
    obs = data["observations"][0]
    assert obs["observation_type"] == "HodClaim"
    assert obs["status_code"] == "unverified_claim"
    assert obs["claim_promoted_to_relationship"] is False


def test_entity_detail_serializes_every_allowed_relationship_with_direction_and_provenance(client, mock_driver, monkeypatch):
    import infonet_api.routers.entities as entities_router
    monkeypatch.setattr(entities_router, "_db_available", lambda: True)
    monkeypatch.setattr(entities_router, "_data_loaded", lambda db, to: True)
    entity_id = "INST-SIT"
    relationship_rows = []
    for index, (relationship_type, (source_type, target_type)) in enumerate(sorted(RELATIONSHIP_DIRECTIONS.items())):
        is_outgoing = index % 2 == 0
        related_type = target_type if is_outgoing else source_type
        props = {
            "id": f"REL-{relationship_type}",
            "source_reference": f"source-{relationship_type}.json",
            "source_observation": f"Observation for {relationship_type}",
            "source_domain": "institutional",
            "original_source_value": relationship_type,
            "verification_status": "source_observation_needs_review",
        }
        if relationship_type == "INSTITUTION_HAS_CLUB":
            props.update({
                "confirmation_source": "user_confirmed",
                "confirmed_on": "2026-10-26",
                "independent_source_verified": False,
            })
        relationship_rows.append({
            "rel_type": relationship_type,
            "is_outgoing": is_outgoing,
            "related_id": f"RELATED-{relationship_type}",
            "related_name": f"Related {relationship_type}",
            "related_type": related_type,
            "rel_props": props,
        })

    def mock_query(q, parameters=None, **kwargs):
        if "MATCH (n:InfonetManaged:Entity {id: $id})" in q and "labels(n)" in q:
            return [{
                "props": {
                    "id": entity_id, "name": "SIT", "source_reference": "sit.csv",
                    "source_observation": "Institution listing", "source_domain": "institutional",
                },
                "labels": ["InfonetManaged", "Entity", "Institution"],
            }]
        if "-[r]-(m:InfonetManaged:Entity)" in q:
            return relationship_rows
        return []

    monkeypatch.setattr(entities_router, "execute_read_query", mock_query)
    response = client.get(f"/api/v1/entities/{entity_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["provenance"]["source_reference"] == "sit.csv"
    assert set(data["related"]) == {relationship_type.lower() for relationship_type in RELATIONSHIP_DIRECTIONS}
    for row in relationship_rows:
        item = data["related"][row["rel_type"].lower()][0]
        assert item["direction"] == ("outgoing" if row["is_outgoing"] else "incoming")
        assert item["relationship_id"] == row["rel_props"]["id"]
        assert item["provenance"]["source_reference"] == row["rel_props"]["source_reference"]
    confirmed = data["related"]["institution_has_club"][0]
    assert confirmed["status_code"] == "user_confirmed_assertion"
    assert confirmed["independent_source_verified"] is False


# ── Graph ─────────────────────────────────────────────────────────────

def test_graph_endpoint(client, mock_driver, monkeypatch):
    """GET /api/v1/graph returns Cytoscape envelope with approved edges and metadata."""
    import infonet_api.routers.graph as graph_router
    monkeypatch.setattr(graph_router, "_db_available", lambda: True)
    monkeypatch.setattr(graph_router, "_data_loaded", lambda db, to: True)

    def mock_query(q, **kwargs):
        if "MATCH (n:InfonetManaged:Entity)" in q:
            return [
                {
                    "id": "DEPT-9d979a8ef1d6",
                    "name": "CSE",
                    "labels": ["InfonetManaged", "Entity", "Department"],
                    "extraction_status": None,
                },
                {
                    "id": "DERIVED-PERSON-3e943445fa58",
                    "name": "Dr. R Sumathi",
                    "labels": ["InfonetManaged", "Entity", "Person"],
                    "extraction_status": "derived_from_saved_snapshot_needs_review",
                },
            ]
        if "MATCH (a:InfonetManaged:Entity)-[r]->(b:InfonetManaged:Entity)" in q:
            return [
                {
                    "source": "DERIVED-PERSON-3e943445fa58",
                    "target": "DEPT-9d979a8ef1d6",
                    "rel_type": "AFFILIATED_WITH",
                    "rel_props": {
                        "confidence_status": "inferred_from_cse_department_page_needs_review",
                        "source_url": "https://sit.ac.in",
                        "source_acceptance_status": "accepted_official_source",
                        "review_status": "not_required",
                        "legacy_confidence_status": "inferred_from_cse_department_page_needs_review",
                    },
                },
                {
                    "source": "DERIVED-PERSON-3e943445fa58",
                    "target": "DEPT-9d979a8ef1d6",
                    "rel_type": "IS_HOD_OF",
                    "rel_props": {
                        "id": "OVERRIDE-IS-HOD-OF-DERIVED-PERSON-3e943445fa58-DEPT-9d979a8ef1d6",
                        "confirmation_source": "user_confirmed",
                        "confirmed_on": Date(2026, 10, 26),
                        "independent_source_verified": False,
                    },
                },
            ]
        return []

    monkeypatch.setattr(graph_router, "execute_read_query", mock_query)

    response = client.get("/api/v1/graph")
    assert response.status_code == 200
    data = response.json()
    assert len(data["nodes"]) == 2
    assert len(data["edges"]) == 2
    assert data["meta"]["node_count"] == 2
    assert data["meta"]["edge_count"] == 2
    assert "IS_HOD_OF" in data["meta"]["relationship_types"]
    assert "AFFILIATED_WITH" in data["meta"]["relationship_types"]
    affiliation_edge = [e["data"] for e in data["edges"] if e["data"]["type"] == "AFFILIATED_WITH"][0]
    assert affiliation_edge["provenance"]["source_acceptance_status"] == "accepted_official_source"
    assert affiliation_edge["provenance"]["review_status"] == "not_required"
    assert affiliation_edge["provenance"]["legacy_confidence_status"] == "inferred_from_cse_department_page_needs_review"

    # Verify IS_HOD_OF edge regression checks
    hod_edge = [e for e in data["edges"] if e["data"]["type"] == "IS_HOD_OF"][0]["data"]
    assert hod_edge["source"] == "DERIVED-PERSON-3e943445fa58"
    assert hod_edge["target"] == "DEPT-9d979a8ef1d6"
    assert hod_edge["status_code"] == "user_confirmed_assertion"
    assert hod_edge["confirmation_source"] == "user_confirmed"
    assert hod_edge["independent_source_verified"] is False
    assert isinstance(hod_edge["confirmed_on"], str)
    assert re.match(r"^\d{4}-\d{2}-\d{2}$", hod_edge["confirmed_on"])
    assert hod_edge["confirmed_on"] == "2026-10-26"
    assert hod_edge["provenance"]["confirmation_source"] == "user_confirmed"
    assert hod_edge["provenance"]["independent_source_verified"] is False


def test_graph_serializes_institutional_edge_provenance_without_inventing_status(client, mock_driver, monkeypatch):
    import infonet_api.routers.graph as graph_router
    monkeypatch.setattr(graph_router, "_db_available", lambda: True)
    monkeypatch.setattr(graph_router, "_data_loaded", lambda db, to: True)

    def mock_query(q, **kwargs):
        if "MATCH (n:InfonetManaged:Entity)" in q:
            return [
                {"id": "INST-SIT", "name": "SIT", "labels": ["InfonetManaged", "Entity", "Institution"]},
                {"id": "CLUB-1", "name": "Robotics Club", "labels": ["InfonetManaged", "Entity", "Club"]},
                {"id": "PERSON-1", "name": "Alex", "labels": ["InfonetManaged", "Entity", "Person"]},
                {"id": "DEPT-1", "name": "ECE", "labels": ["InfonetManaged", "Entity", "Department"]},
            ]
        if "MATCH (a:InfonetManaged:Entity)-[r]->(b:InfonetManaged:Entity)" in q:
            return [
                {
                    "source": "INST-SIT", "target": "CLUB-1", "rel_type": "INSTITUTION_HAS_CLUB",
                    "rel_props": {
                        "id": "REL-INST-CLUB", "source_reference": "clubs.csv",
                        "source_observation": "Institution club directory", "source_domain": "clubs",
                        "original_source_value": "Robotics Club",
                        "verification_status": "source_observation_needs_review",
                    },
                },
                {
                    "source": "PERSON-1", "target": "DEPT-1", "rel_type": "IS_HOD_OF",
                    "rel_props": {"confidence_status": "inferred_other_source_needs_review"},
                },
            ]
        return []

    monkeypatch.setattr(graph_router, "execute_read_query", mock_query)
    response = client.get("/api/v1/graph")
    assert response.status_code == 200
    data = response.json()
    club_edge = next(edge["data"] for edge in data["edges"] if edge["data"]["type"] == "INSTITUTION_HAS_CLUB")
    assert club_edge["status_code"] == "source_stated_needs_review"
    assert club_edge["provenance"]["source_reference"] == "clubs.csv"
    assert club_edge["provenance"]["source_observation"] == "Institution club directory"
    hod_edge = next(edge["data"] for edge in data["edges"] if edge["data"]["type"] == "IS_HOD_OF")
    assert hod_edge["status_code"] == "inferred_link"
    assert hod_edge["confirmation_source"] is None


def test_graph_endpoint_81_dataset_mock(client, mock_driver, monkeypatch):
    """Regression test ensuring 81 nodes and 81 edges contract with IS_HOD_OF edge."""
    from neo4j.time import Date
    import infonet_api.routers.graph as graph_router
    monkeypatch.setattr(graph_router, "_db_available", lambda: True)
    monkeypatch.setattr(graph_router, "_data_loaded", lambda db, to: True)

    mock_nodes = [{"id": f"NODE-{i}", "name": f"Node {i}", "labels": ["InfonetManaged", "Entity", "Person"], "extraction_status": None} for i in range(80)]
    mock_nodes.append({"id": "DEPT-9d979a8ef1d6", "name": "CSE", "labels": ["InfonetManaged", "Entity", "Department"], "extraction_status": None})

    mock_edges = [
        {"source": f"NODE-{i}", "target": "DEPT-9d979a8ef1d6", "rel_type": "AFFILIATED_WITH", "rel_props": {"confidence_status": "inferred_from_cse_department_page_needs_review"}}
        for i in range(80)
    ]
    mock_edges.append({
        "source": "DERIVED-PERSON-3e943445fa58",
        "target": "DEPT-9d979a8ef1d6",
        "rel_type": "IS_HOD_OF",
        "rel_props": {
            "id": "OVERRIDE-IS-HOD-OF-DERIVED-PERSON-3e943445fa58-DEPT-9d979a8ef1d6",
            "confirmation_source": "user_confirmed",
            "confirmed_on": Date(2026, 10, 26),
            "independent_source_verified": False,
        },
    })

    def mock_query(q, **kwargs):
        if "MATCH (n:InfonetManaged:Entity)" in q:
            return mock_nodes
        if "MATCH (a:InfonetManaged:Entity)-[r]->(b:InfonetManaged:Entity)" in q:
            return mock_edges
        return []

    monkeypatch.setattr(graph_router, "execute_read_query", mock_query)

    response = client.get("/api/v1/graph")
    assert response.status_code == 200
    data = response.json()
    assert len(data["nodes"]) == 81
    assert len(data["edges"]) == 81
    assert data["meta"]["node_count"] == 81
    assert data["meta"]["edge_count"] == 81
    assert "IS_HOD_OF" in data["meta"]["relationship_types"]

    hod_edge = [e for e in data["edges"] if e["data"]["type"] == "IS_HOD_OF"][0]["data"]
    assert hod_edge["source"] == "DERIVED-PERSON-3e943445fa58"
    assert hod_edge["target"] == "DEPT-9d979a8ef1d6"
    assert hod_edge["status_code"] == "user_confirmed_assertion"
    assert hod_edge["confirmation_source"] == "user_confirmed"
    assert hod_edge["independent_source_verified"] is False
    assert isinstance(hod_edge["confirmed_on"], str)
    assert re.match(r"^\d{4}-\d{2}-\d{2}$", hod_edge["confirmed_on"])
    assert hod_edge["confirmed_on"] == "2026-10-26"


# ── Data Quality ──────────────────────────────────────────────────────

def test_data_quality_endpoint(client, mock_driver, monkeypatch):
    """Live relationship findings stay separate from pipeline and note findings."""
    import infonet_api.routers.data_quality as dq_router
    monkeypatch.setattr(dq_router, "_db_available", lambda: True)
    monkeypatch.setattr(dq_router, "_data_loaded", lambda db, to: True)
    monkeypatch.setattr(dq_router, "load_project_notes", lambda: [
        {
            "id": "PN-02", "kind": "program_provenance",
            "applies_to": {"entity_type": "Program", "name": "Research Program"},
            "text": "A maintained provenance note.", "source_refs": ["notes/source.md"],
        },
        {
            "id": "PN-03", "kind": "summary_vs_table",
            "applies_to": {"entity_type": "Department", "name": "New Department"},
            "text": "A maintained department note.",
            "quotes": ["three autonomous programs", "present intake of 240"],
            "source_refs": ["notes/department.md"],
        },
        {"id": "PN-HOD", "kind": "source_claim", "text": "Historical HOD claim"},
    ])

    executed_queries = []
    def mock_query(q, parameters=None, **kwargs):
        executed_queries.append(q)
        if "type(r) IN $relationship_types" in q:
            return [{
                "total": 4, "user_confirmed": 1, "inferred": 3, "needs_review": 2,
                "source_ids": ["DEPT-NEW"], "target_ids": ["CLUB-NEW"],
            }]
        if "Entity:Program" in q:
            return [
                {"id": "PROGRAM-RESEARCH", "name": "Research Program", "department_id": "DEPT-NEW"},
                {"id": "PROGRAM-A", "name": "Conflicting Program", "department_id": "DEPT-NEW", "conflict_group": "PROG-CONFLICT-NEW", "duration": "2 years"},
                {"id": "PROGRAM-B", "name": "Conflicting Program", "department_id": "DEPT-NEW", "conflict_group": "PROG-CONFLICT-NEW", "duration": "3 years"},
            ]
        if "Entity:Department" in q:
            return [
                {"id": "DEPT-NEW", "name": "New Department", "description": "three autonomous programs; present intake of 240"},
                {"id": "DEPT-OTHER", "name": "Other Department", "description": "General department description"},
            ]
        return []

    monkeypatch.setattr(dq_router, "execute_read_query", mock_query)

    response = client.get("/api/v1/data-quality")
    assert response.status_code == 200
    data = response.json()
    items = {item["kind"]: item for item in data["items"]}
    assert data["total"] == 4
    assert items["conflict"]["details"]["conflicting_entity_ids"] == ["PROGRAM-A", "PROGRAM-B"]
    assert items["conflict"]["id"] == "DQI-02:PROG-CONFLICT-NEW"
    assert items["conflict"]["details"]["conflicting_fields"] == {"duration": ["2 years", "3 years"]}
    assert items["provenance_gap"]["entity_refs"] == ["PROGRAM-RESEARCH"]
    assert items["provenance_gap"]["source_refs"] == ["notes/source.md"]
    assert items["summary_vs_table"]["entity_refs"] == ["DEPT-NEW", "PROGRAM-RESEARCH", "PROGRAM-A", "PROGRAM-B"]
    assert items["summary_vs_table"]["details"]["program_count"] == 3
    assert items["relationship_review"]["details"]["relationships_total"] == 4
    assert items["relationship_review"]["details"]["relationships_needing_review"] == 2
    assert items["relationship_review"]["entity_refs"] == ["CLUB-NEW", "DEPT-NEW"]
    assert all("DEPT-9d979a8ef1d6" not in str(item) for item in data["items"])
    assert all(item["kind"] != "source_claim" for item in data["items"])
    review_query = next(query for query in executed_queries if "type(r) IN $relationship_types" in query)
    assert "source_acceptance_status" in review_query
    assert "accepted_official_source" in review_query
    assert "review_status" in review_query


def test_data_quality_omits_absent_pipeline_observations_and_orphan_notes(client, mock_driver, monkeypatch):
    import infonet_api.routers.data_quality as dq_router
    monkeypatch.setattr(dq_router, "_db_available", lambda: True)
    monkeypatch.setattr(dq_router, "_data_loaded", lambda db, to: True)
    monkeypatch.setattr(dq_router, "load_project_notes", lambda: [])

    def mock_query(q, parameters=None, **kwargs):
        if "type(r) IN $relationship_types" in q:
            return [{
                "total": 1, "user_confirmed": 1, "inferred": 0, "needs_review": 0,
                "source_ids": [], "target_ids": [],
            }]
        return []

    monkeypatch.setattr(dq_router, "execute_read_query", mock_query)
    response = client.get("/api/v1/data-quality")
    assert response.status_code == 200
    assert response.json() == {"items": [], "total": 0}


def test_data_quality_live_graph_logic_has_no_cse_entity_ids():
    import inspect
    import infonet_api.routers.data_quality as dq_router
    source = inspect.getsource(dq_router.data_quality)
    assert "DEPT-9d979a8ef1d6" not in source
    assert "DERIVED-PROG-" not in source


def test_data_quality_does_not_flag_confirmed_hod_when_independent_check_is_false(client, mock_driver, monkeypatch):
    import infonet_api.routers.data_quality as dq_router
    monkeypatch.setattr(dq_router, "_db_available", lambda: True)
    monkeypatch.setattr(dq_router, "_data_loaded", lambda db, to: True)
    captured_queries = []

    def mock_query(q, parameters=None, **kwargs):
        captured_queries.append(q)
        if "type(r) IN $relationship_types" in q:
            return [{
                "total": 1, "user_confirmed": 1, "inferred": 0, "needs_review": 0,
                "source_ids": [], "target_ids": [],
            }]
        return []

    monkeypatch.setattr(dq_router, "execute_read_query", mock_query)
    response = client.get("/api/v1/data-quality")
    assert response.status_code == 200
    assert response.json() == {"items": [], "total": 0}
    rel_query = next(query for query in captured_queries if "type(r) IN $relationship_types" in query)
    assert "coalesce(r.confirmation_source, '') <> 'user_confirmed'" in rel_query


def test_data_quality_does_not_flag_confirmed_hod_when_independent_check_is_false(client, mock_driver, monkeypatch):
    import infonet_api.routers.data_quality as dq_router
    monkeypatch.setattr(dq_router, "_db_available", lambda: True)
    monkeypatch.setattr(dq_router, "_data_loaded", lambda db, to: True)
    monkeypatch.setattr(dq_router, "execute_read_query", lambda *args, **kwargs: [{
        "total": 1, "user_confirmed": 1, "inferred": 0, "needs_review": 0,
        "source_ids": [], "target_ids": [],
    }])

    response = client.get("/api/v1/data-quality")
    assert response.status_code == 200
    data = response.json()
    assert "DQI-01" not in {item["id"] for item in data["items"]}
    assert "DQI-04" not in {item["id"] for item in data["items"]}
