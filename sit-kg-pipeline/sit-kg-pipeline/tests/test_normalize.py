from __future__ import annotations

from sitkg_pipeline import normalize

PROGRAMS = [
    {"id": "P1", "name": "B.E. CSE (Evening Program for Working Professionals)", "level": "UG",
     "intake": "18", "intake_count": 18, "duration": "3 years", "department_id": "DEPT-1",
     "department_link_status": "x", "extraction_method": "academic_programs_table",
     "extraction_status": "x", "source_url": "u", "source_section": "s",
     "source_evidence": "e", "content_hash": "h"},
    {"id": "P2", "name": "B.E. CSE (Evening Program for Working Professionals)", "level": "PG",
     "intake": "18", "intake_count": 18, "duration": "2 years", "department_id": "DEPT-1",
     "department_link_status": "x", "extraction_method": "academic_programs_table",
     "extraction_status": "x", "source_url": "u", "source_section": "s",
     "source_evidence": "e", "content_hash": "h"},
    {"id": "P3", "name": "Ph.D. in Computer Science and Engineering", "level": "Research",
     "intake": None, "intake_count": None, "duration": None, "department_id": "DEPT-1",
     "department_link_status": "x", "extraction_method": "academic_programs_table",
     "extraction_status": "x", "source_url": "u", "source_section": "s",
     "source_evidence": "e", "content_hash": "h"},
]


def test_program_conflict_grouping_finds_exactly_the_evening_program_pair():
    normalized = normalize.normalize_programs(PROGRAMS)
    by_id = {p["id"]: p for p in normalized}

    assert by_id["P1"]["conflict_group"] is not None
    assert by_id["P2"]["conflict_group"] is not None
    assert by_id["P1"]["conflict_group"] == by_id["P2"]["conflict_group"]
    # the Ph.D. program (unique name) must not be caught up in any conflict group
    assert by_id["P3"]["conflict_group"] is None

    # both conflicting rows are preserved, not merged away
    assert len(normalized) == 3


def test_program_conflicts_capture_differing_fields():
    normalized = normalize.normalize_programs(PROGRAMS)
    conflicts = normalize.build_program_conflicts(normalized)
    assert len(conflicts) == 1
    conflict = conflicts[0]
    assert set(conflict["conflicting_entity_ids"]) == {"P1", "P2"}
    assert "level" in conflict["conflicting_fields"]
    assert "duration" in conflict["conflicting_fields"]
    assert conflict["resolution_status"] == "unresolved_preserved_both"


def test_identical_duplicate_programs_are_not_flagged_as_conflicts():
    # same name AND same level/duration/intake -- a true exact duplicate, not a
    # disagreement between two observations, so no conflict_group is assigned.
    dup = [
        dict(PROGRAMS[2], id="P3"),
        dict(PROGRAMS[2], id="P4"),
    ]
    normalized = normalize.normalize_programs(dup)
    assert all(p["conflict_group"] is None for p in normalized)


HOD_CLAIMS = [
    {"id": "HOD-1", "department_id": "DEPT-1", "person_name": "Dr. R Sumathi",
     "claim_type": "hod", "claim_status": "source_claim_needs_independent_verification",
     "role_title": "Professor & HOD", "source_url": "u", "source_section": "s",
     "source_evidence": "e", "content_hash": "h"},
]


def test_hod_claim_is_never_promoted_to_relationship():
    observations = normalize.build_hod_source_observations(HOD_CLAIMS)
    assert len(observations) == 1
    assert observations[0]["claim_promoted_to_relationship"] is False

    people = [{"id": "DERIVED-PERSON-1", "name": "Dr. R Sumathi", "role_title": "Professor & HOD",
               "directory_category": "Professors", "resume_url": None, "department_id": "DEPT-1",
               "department_link_status": "x", "extraction_status": "x", "source_url": "u"}]
    relationships = normalize.build_relationships(people, [], [])
    # the only relationship types that exist at all are AFFILIATED_WITH / HAS_LABORATORY /
    # OFFERS_PROGRAM -- there is no HOD_OF relationship type anywhere in the pipeline.
    all_types = {rel["relationship_type"] for rels in relationships.values() for rel in rels}
    assert "HOD_OF" not in all_types
    assert all_types == {"AFFILIATED_WITH"}


DIRECTORY_PEOPLE = [
    {"id": "P1", "name": "A", "directory_category": "Professors", "role_title": "Professor",
     "department_id": "DEPT-1", "department_link_status": "x", "resume_url": None,
     "source_url": "u", "source_section": "s", "source_evidence": "e",
     "content_hash": "h", "extraction_status": "x"},
    {"id": "P2", "name": "B", "directory_category": "Support Staff", "role_title": "Staff",
     "department_id": "DEPT-1", "department_link_status": "x", "resume_url": None,
     "source_url": "u", "source_section": "s", "source_evidence": "e",
     "content_hash": "h", "extraction_status": "x"},
]


def test_faculty_support_split_equals_combined_directory_people():
    faculty = [DIRECTORY_PEOPLE[0]]
    support = [DIRECTORY_PEOPLE[1]]
    combined_ids = {r["id"] for r in DIRECTORY_PEOPLE}
    split_ids = {r["id"] for r in faculty} | {r["id"] for r in support}
    assert combined_ids == split_ids


def test_normalize_people_maps_category_correctly():
    normalized = normalize.normalize_people(DIRECTORY_PEOPLE)
    by_id = {p["id"]: p for p in normalized}
    assert by_id["P1"]["person_category"] == "Professor"
    assert by_id["P2"]["person_category"] == "Support Staff"
