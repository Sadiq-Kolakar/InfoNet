from __future__ import annotations

from sitkg_pipeline import validation

GOOD_PERSON = {
    "id": "DERIVED-PERSON-1",
    "name": "Dr. Test Person",
    "directory_category": "Professors",
    "role_title": "Professor",
    "department_id": "DEPT-1",
    "department_link_status": "inferred_from_cse_department_page_needs_review",
    "resume_url": "https://sit.ac.in/resume.pdf",
    "source_url": "https://sit.ac.in/cse/",
    "extraction_status": "derived_from_saved_snapshot_needs_review",
    "content_hash": "a" * 64,
}


def test_valid_person_record_has_no_issues():
    report = validation.validate_people([GOOD_PERSON])
    assert report.errors() == []
    assert report.warnings() == []


def test_missing_required_field_is_error():
    bad = dict(GOOD_PERSON)
    del bad["role_title"]
    report = validation.validate_people([bad])
    assert any(i.field_name == "role_title" and i.severity == "ERROR" for i in report.errors())


def test_empty_required_field_is_error():
    bad = dict(GOOD_PERSON, name="")
    report = validation.validate_people([bad])
    assert any(i.field_name == "name" and i.severity == "ERROR" for i in report.errors())


def test_null_resume_url_is_allowed_not_an_error():
    ok = dict(GOOD_PERSON, resume_url=None)
    report = validation.validate_people([ok])
    assert report.errors() == []


def test_unknown_directory_category_is_warning_not_error():
    bad = dict(GOOD_PERSON, directory_category="Visiting Faculty")
    report = validation.validate_people([bad])
    assert report.errors() == []
    assert any(i.field_name == "directory_category" and i.severity == "WARNING" for i in report.warnings())


def test_duplicate_person_ids_detected():
    a = dict(GOOD_PERSON)
    b = dict(GOOD_PERSON)  # same id
    report = validation.validate_people([a, b])
    assert any(i.severity == "ERROR" and "duplicate id" in i.message for i in report.errors())


def test_resume_url_not_http_is_warning():
    bad = dict(GOOD_PERSON, resume_url="ftp://sit.ac.in/resume.pdf")
    report = validation.validate_people([bad])
    assert any(i.field_name == "resume_url" and i.severity == "WARNING" for i in report.warnings())


GOOD_LAB = {
    "id": "DERIVED-LAB-1",
    "name": "Test Lab",
    "department_id": "DEPT-1",
    "department_link_status": "inferred_from_cse_department_page_needs_review",
    "extraction_method": "explicit_laboratory_names_sentence_split",
    "extraction_status": "derived_from_saved_snapshot_needs_review",
    "source_url": "https://sit.ac.in/cse/",
    "content_hash": "a" * 64,
}


def test_duplicate_lab_names_flagged_as_warning():
    a = dict(GOOD_LAB, id="DERIVED-LAB-1", name="Same Name")
    b = dict(GOOD_LAB, id="DERIVED-LAB-2", name="Same Name")
    report = validation.validate_laboratories([a, b])
    assert report.errors() == []
    assert any("appears more than once" in i.message for i in report.warnings())


GOOD_PROGRAM = {
    "id": "DERIVED-PROG-1",
    "name": "Test Program",
    "level": "UG",
    "intake": "60",
    "intake_count": 60,
    "duration": "4 years",
    "department_id": "DEPT-1",
    "department_link_status": "inferred_from_cse_department_page_needs_review",
    "extraction_method": "academic_programs_table",
    "extraction_status": "derived_from_saved_snapshot_needs_review",
    "source_url": "https://sit.ac.in/cse/",
    "content_hash": "a" * 64,
}


def test_program_null_duration_and_intake_allowed():
    phd = dict(GOOD_PROGRAM, id="DERIVED-PROG-2", level="Research", duration=None, intake=None, intake_count=None)
    report = validation.validate_programs([phd])
    assert report.errors() == []


def test_program_unknown_level_is_warning():
    bad = dict(GOOD_PROGRAM, level="Diploma")
    report = validation.validate_programs([bad])
    assert report.errors() == []
    assert any(i.field_name == "level" for i in report.warnings())


def test_referential_integrity_detects_dangling_person_department():
    relationships = {
        "person_affiliated_with_department": [
            {"id": "REL-1", "person_id": "DERIVED-PERSON-1", "department_id": "DEPT-UNKNOWN"}
        ],
        "department_has_laboratory": [],
        "department_offers_program": [],
    }
    report = validation.validate_referential_integrity(
        department_ids={"DEPT-1"},
        person_ids={"DERIVED-PERSON-1"},
        laboratory_ids=set(),
        program_ids=set(),
        relationships=relationships,
        hod_claims=[],
    )
    assert any(i.field_name == "department_id" for i in report.errors())


def test_referential_integrity_detects_dangling_hod_department():
    report = validation.validate_referential_integrity(
        department_ids={"DEPT-1"},
        person_ids=set(),
        laboratory_ids=set(),
        program_ids=set(),
        relationships={"person_affiliated_with_department": [], "department_has_laboratory": [], "department_offers_program": []},
        hod_claims=[{"id": "HOD-1", "department_id": "DEPT-MISSING"}],
    )
    assert any(i.record_type == "hod_claim" for i in report.errors())


def test_referential_integrity_passes_when_everything_resolves():
    relationships = {
        "person_affiliated_with_department": [{"id": "REL-1", "person_id": "P1", "department_id": "DEPT-1"}],
        "department_has_laboratory": [{"id": "REL-2", "department_id": "DEPT-1", "laboratory_id": "LAB-1"}],
        "department_offers_program": [{"id": "REL-3", "department_id": "DEPT-1", "program_id": "PROG-1"}],
    }
    report = validation.validate_referential_integrity(
        department_ids={"DEPT-1"},
        person_ids={"P1"},
        laboratory_ids={"LAB-1"},
        program_ids={"PROG-1"},
        relationships=relationships,
        hod_claims=[{"id": "HOD-1", "department_id": "DEPT-1"}],
    )
    assert report.errors() == []
