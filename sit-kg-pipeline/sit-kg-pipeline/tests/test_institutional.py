import pytest

from sitkg_pipeline.institutional import normalize_institutional_records


def record(id, type, name, domain, associated_department_id=None):
    return {
        "id": id, "type": type, "name": name, "source_domain": domain,
        "source_reference": f"{domain}.csv", "source_observation": name,
        "verification_status": "source_observation_needs_review",
        "original_source_value": name,
        "associated_department_id": associated_department_id,
    }


def relationship(id, type, source_id, target_id):
    return {
        "id": id, "relationship_type": type, "source_id": source_id,
        "target_id": target_id, "source_domain": "institutional",
        "source_reference": "institutional.csv", "source_observation": id,
        "verification_status": "source_observation_needs_review",
        "original_source_value": id,
    }


def test_domains_remain_independent_and_clubs_are_not_auto_assigned():
    data = normalize_institutional_records([
        record("INST-SIT", "Institution", "Siddaganga Institute of Technology", "institution"),
        record("DEPT-CSE", "Department", "CSE", "cse"),
        record("DEPT-ECE", "Department", "ECE", "ece"),
        record("DEPT-ISE", "Department", "ISE", "ise"),
        record("CLUB-1", "Club", "Robotics Club", "clubs"),
    ], [
        relationship("R1", "INSTITUTION_HAS_DEPARTMENT", "INST-SIT", "DEPT-CSE"),
        relationship("R2", "INSTITUTION_HAS_DEPARTMENT", "INST-SIT", "DEPT-ECE"),
        relationship("R3", "INSTITUTION_HAS_DEPARTMENT", "INST-SIT", "DEPT-ISE"),
        relationship("R4", "INSTITUTION_HAS_CLUB", "INST-SIT", "CLUB-1"),
    ])
    entities = {item["id"]: item for item in data["entities"]}
    assert entities["CLUB-1"]["associated_department_id"] is None
    assert [r["relationship_type"] for r in data["relationships"]] == [
        "INSTITUTION_HAS_DEPARTMENT", "INSTITUTION_HAS_DEPARTMENT",
        "INSTITUTION_HAS_DEPARTMENT", "INSTITUTION_HAS_CLUB",
    ]


def test_association_requires_supported_relationship_and_duplicate_is_preserved():
    data = normalize_institutional_records([
        record("DEPT-CSE", "Department", "CSE", "cse"),
        record("CLUB-1", "Club", "Code Club", "clubs", "DEPT-CSE"),
        record("P-CSE", "Person", "Alex", "cse"),
        record("P-ECE", "Person", "Alex", "ece"),
    ], [relationship("R1", "CLUB_ASSOCIATED_WITH_DEPARTMENT", "CLUB-1", "DEPT-CSE")])
    assert data["duplicate_candidates"][0]["candidate_entity_ids"] == ["P-CSE", "P-ECE"]
    entities = {item["id"]: item for item in data["entities"]}
    assert entities["CLUB-1"]["associated_department_id"] == "DEPT-CSE"


def test_rejects_invalid_relationship_endpoint_and_missing_provenance():
    with pytest.raises(ValueError, match="endpoints"):
        normalize_institutional_records([
            record("DEPT-CSE", "Department", "CSE", "cse"),
            record("CLUB-1", "Club", "Code Club", "clubs"),
        ], [relationship("R1", "INSTITUTION_HAS_CLUB", "DEPT-CSE", "CLUB-1")])
    bad = record("DEPT-CSE", "Department", "CSE", "cse")
    bad.pop("original_source_value")
    with pytest.raises(ValueError, match="missing provenance"):
        normalize_institutional_records([bad], [])
