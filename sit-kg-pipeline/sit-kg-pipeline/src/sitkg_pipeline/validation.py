"""Record-level validation: required fields, allow-lists, duplicate-ID detection,
and referential integrity checks.

Design choice: validators *collect* ValidationIssue objects rather than raising on
the first problem, so a single pipeline run surfaces everything wrong with the
input in one pass (mirrors how the original bundle's own data_quality.md reads).
The only hard failure (raised exception) is snapshot hash-integrity, handled in
hashing.py, because normalizing data whose source can't be verified isn't safe to
silently continue from.

The allow-lists below were derived by enumerating every distinct value actually
present in the recovery bundle (see the project's validation_report.md for the
inspection that produced them). A future bundle introducing a new value for one
of these fields will surface as a WARNING issue, not a silent pass-through -- that
is intentional, so a drifting upstream scraper gets caught here.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable


# --- Allow-lists discovered during inspection of the recovery bundle ---

DIRECTORY_CATEGORIES = {"Professors", "Associate Professors", "Assistant Professors", "Support Staff"}
DEPARTMENT_LINK_STATUSES = {"inferred_from_cse_department_page_needs_review"}
EXTRACTION_STATUSES = {"derived_from_saved_snapshot_needs_review"}
LAB_EXTRACTION_METHODS = {"explicit_laboratory_names_sentence_split"}
PROGRAM_EXTRACTION_METHODS = {"academic_programs_table"}
PROGRAM_LEVELS = {"UG", "PG", "Research"}
HOD_CLAIM_TYPES = {"hod"}
HOD_CLAIM_STATUSES = {"source_claim_needs_independent_verification"}


@dataclass
class ValidationIssue:
    severity: str  # "ERROR" or "WARNING"
    record_type: str
    record_id: str | None
    field_name: str | None
    message: str

    def as_line(self) -> str:
        where = f"{self.record_type}:{self.record_id or '?'}"
        if self.field_name:
            where += f".{self.field_name}"
        return f"[{self.severity}] {where}: {self.message}"


@dataclass
class ValidationReport:
    issues: list[ValidationIssue] = field(default_factory=list)

    def add(self, severity: str, record_type: str, record_id: str | None, field_name: str | None, message: str) -> None:
        self.issues.append(ValidationIssue(severity, record_type, record_id, field_name, message))

    def errors(self) -> list[ValidationIssue]:
        return [i for i in self.issues if i.severity == "ERROR"]

    def warnings(self) -> list[ValidationIssue]:
        return [i for i in self.issues if i.severity == "WARNING"]

    def extend(self, other: "ValidationReport") -> None:
        self.issues.extend(other.issues)


def _require(report: ValidationReport, record: dict[str, Any], record_type: str, rec_id_field: str,
             required_fields: Iterable[str], nullable_fields: Iterable[str] = ()) -> None:
    rec_id = record.get(rec_id_field)
    if not rec_id:
        report.add("ERROR", record_type, None, rec_id_field, "missing or empty record id")
    for f in required_fields:
        if f in nullable_fields:
            continue
        val = record.get(f, "__MISSING__")
        if val == "__MISSING__":
            report.add("ERROR", record_type, rec_id, f, "required field missing")
        elif val in (None, "", []):
            report.add("ERROR", record_type, rec_id, f, "required field is empty/null")


def _check_allowed(report: ValidationReport, record: dict[str, Any], record_type: str, rec_id_field: str,
                    field_name: str, allowed: set[str]) -> None:
    rec_id = record.get(rec_id_field)
    val = record.get(field_name)
    if val is not None and val not in allowed:
        report.add("WARNING", record_type, rec_id, field_name,
                    f"value {val!r} not in known allow-list {sorted(allowed)}")


def _check_duplicate_ids(report: ValidationReport, records: list[dict[str, Any]], record_type: str, rec_id_field: str = "id") -> None:
    seen: dict[str, int] = {}
    for record in records:
        rid = record.get(rec_id_field)
        if rid is None:
            continue
        seen[rid] = seen.get(rid, 0) + 1
    for rid, count in seen.items():
        if count > 1:
            report.add("ERROR", record_type, rid, rec_id_field, f"duplicate id appears {count} times")


def validate_departments(records: list[dict[str, Any]]) -> ValidationReport:
    report = ValidationReport()
    _check_duplicate_ids(report, records, "department")
    for record in records:
        _require(report, record, "department", "id", ["id", "name", "source_url", "content_hash"])
    return report


def validate_people(records: list[dict[str, Any]]) -> ValidationReport:
    report = ValidationReport()
    _check_duplicate_ids(report, records, "person")
    for record in records:
        _require(
            report, record, "person", "id",
            ["id", "name", "directory_category", "role_title", "department_id",
             "department_link_status", "source_url", "content_hash", "extraction_status"],
            nullable_fields=["resume_url"],
        )
        _check_allowed(report, record, "person", "id", "directory_category", DIRECTORY_CATEGORIES)
        _check_allowed(report, record, "person", "id", "department_link_status", DEPARTMENT_LINK_STATUSES)
        _check_allowed(report, record, "person", "id", "extraction_status", EXTRACTION_STATUSES)
        resume_url = record.get("resume_url")
        if resume_url and not str(resume_url).startswith("http"):
            report.add("WARNING", "person", record.get("id"), "resume_url", f"does not look like an http(s) URL: {resume_url!r}")
    return report


def validate_laboratories(records: list[dict[str, Any]]) -> ValidationReport:
    report = ValidationReport()
    _check_duplicate_ids(report, records, "laboratory")
    for record in records:
        _require(
            report, record, "laboratory", "id",
            ["id", "name", "department_id", "department_link_status", "source_url",
             "content_hash", "extraction_method", "extraction_status"],
        )
        _check_allowed(report, record, "laboratory", "id", "department_link_status", DEPARTMENT_LINK_STATUSES)
        _check_allowed(report, record, "laboratory", "id", "extraction_status", EXTRACTION_STATUSES)
        _check_allowed(report, record, "laboratory", "id", "extraction_method", LAB_EXTRACTION_METHODS)
    names = [r.get("name") for r in records]
    dupes = {n for n in names if n and names.count(n) > 1}
    for n in dupes:
        report.add("WARNING", "laboratory", None, "name", f"laboratory name appears more than once: {n!r}")
    return report


def validate_programs(records: list[dict[str, Any]]) -> ValidationReport:
    report = ValidationReport()
    _check_duplicate_ids(report, records, "program")
    for record in records:
        _require(
            report, record, "program", "id",
            ["id", "name", "level", "department_id", "department_link_status",
             "source_url", "content_hash", "extraction_method", "extraction_status"],
            nullable_fields=["duration", "intake", "intake_count"],
        )
        _check_allowed(report, record, "program", "id", "level", PROGRAM_LEVELS)
        _check_allowed(report, record, "program", "id", "department_link_status", DEPARTMENT_LINK_STATUSES)
        _check_allowed(report, record, "program", "id", "extraction_status", EXTRACTION_STATUSES)
        _check_allowed(report, record, "program", "id", "extraction_method", PROGRAM_EXTRACTION_METHODS)
    return report


def validate_hod_claims(records: list[dict[str, Any]]) -> ValidationReport:
    report = ValidationReport()
    _check_duplicate_ids(report, records, "hod_claim")
    for record in records:
        _require(
            report, record, "hod_claim", "id",
            ["id", "department_id", "person_name", "claim_type", "claim_status",
             "role_title", "source_url"],
        )
        _check_allowed(report, record, "hod_claim", "id", "claim_type", HOD_CLAIM_TYPES)
        _check_allowed(report, record, "hod_claim", "id", "claim_status", HOD_CLAIM_STATUSES)
    return report


def validate_referential_integrity(
    department_ids: set[str],
    person_ids: set[str],
    laboratory_ids: set[str],
    program_ids: set[str],
    relationships: dict[str, list[dict[str, Any]]],
    hod_claims: list[dict[str, Any]],
) -> ValidationReport:
    """Every foreign-key-like reference in a relationship or source observation
    must resolve to an entity id that actually exists.
    """
    report = ValidationReport()

    for rel in relationships.get("person_affiliated_with_department", []):
        if rel["person_id"] not in person_ids:
            report.add("ERROR", "relationship", rel.get("id"), "person_id", f"unknown person_id {rel['person_id']!r}")
        if rel["department_id"] not in department_ids:
            report.add("ERROR", "relationship", rel.get("id"), "department_id", f"unknown department_id {rel['department_id']!r}")

    for rel in relationships.get("department_has_laboratory", []):
        if rel["laboratory_id"] not in laboratory_ids:
            report.add("ERROR", "relationship", rel.get("id"), "laboratory_id", f"unknown laboratory_id {rel['laboratory_id']!r}")
        if rel["department_id"] not in department_ids:
            report.add("ERROR", "relationship", rel.get("id"), "department_id", f"unknown department_id {rel['department_id']!r}")

    for rel in relationships.get("department_offers_program", []):
        if rel["program_id"] not in program_ids:
            report.add("ERROR", "relationship", rel.get("id"), "program_id", f"unknown program_id {rel['program_id']!r}")
        if rel["department_id"] not in department_ids:
            report.add("ERROR", "relationship", rel.get("id"), "department_id", f"unknown department_id {rel['department_id']!r}")

    for claim in hod_claims:
        if claim["department_id"] not in department_ids:
            report.add("ERROR", "hod_claim", claim.get("id"), "department_id", f"unknown department_id {claim['department_id']!r}")

    return report
