"""Pipeline orchestration: input bundle -> hash-verify -> validate -> normalize ->
write normalized outputs + validation report.

This is Stage 1 only. It does not write to Neo4j, does not build an app, and does
not make any network requests -- every record processed here already exists in
the uploaded recovery bundle.
"""
from __future__ import annotations

import json
import shutil
from dataclasses import dataclass, field as dc_field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import io_utils, normalize, validation
from .hashing import HashIntegrityError, verify_snapshot_integrity

PACKAGE_VERSION = "0.1.0"

ENTITY_FIELDS = {
    "departments": ["id", "name", "description", "source_url", "content_hash"],
    "people": ["id", "name", "role_title", "directory_category", "person_category",
               "resume_url", "department_id", "department_link_status",
               "extraction_status", "source_url", "source_section",
               "source_evidence", "content_hash"],
    "laboratories": ["id", "name", "department_id", "department_link_status",
                      "extraction_method", "extraction_status", "source_url",
                      "source_section", "content_hash"],
    "programs": ["id", "name", "level", "intake", "intake_count", "duration",
                 "department_id", "department_link_status", "extraction_method",
                 "extraction_status", "source_url", "source_section",
                 "source_evidence", "content_hash", "conflict_group"],
}

RELATIONSHIP_FIELDS = {
    "person_affiliated_with_department": ["id", "relationship_type", "person_id",
                                           "department_id", "confidence_status", "source_url"],
    "department_has_laboratory": ["id", "relationship_type", "department_id",
                                   "laboratory_id", "confidence_status", "source_url"],
    "department_offers_program": ["id", "relationship_type", "department_id",
                                   "program_id", "confidence_status", "source_url"],
}

SOURCE_OBS_FIELDS = {
    "hod_claims": ["id", "department_id", "person_name", "claim_type", "claim_status",
                   "role_title", "source_url", "source_section", "source_evidence",
                   "content_hash", "claim_promoted_to_relationship"],
    "program_conflicts": ["id", "program_name", "conflicting_entity_ids",
                           "conflicting_fields", "resolution_status"],
}


@dataclass
class PipelineResult:
    counts: dict[str, int] = dc_field(default_factory=dict)
    errors: list[validation.ValidationIssue] = dc_field(default_factory=list)
    warnings: list[validation.ValidationIssue] = dc_field(default_factory=list)
    verified_hash: str = ""
    output_dir: Path | None = None


def _find_bundle_root(extracted_dir: Path) -> Path:
    """The recovery bundle zip nests a directory inside itself; locate the
    actual bundle root (the directory that directly contains derived/ and
    source/), regardless of nesting depth.
    """
    for candidate in [extracted_dir, *extracted_dir.rglob("*")]:
        if candidate.is_dir() and (candidate / "derived").is_dir() and (candidate / "source").is_dir():
            return candidate
    raise FileNotFoundError(
        f"Could not locate a bundle root (dir containing derived/ and source/) under {extracted_dir}"
    )


def run(input_zip: Path, output_dir: Path) -> PipelineResult:
    input_zip = Path(input_zip)
    output_dir = Path(output_dir)
    if output_dir.exists():
        shutil.rmtree(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # --- Stage 0: preserve original input verbatim ---
    input_copy_dir = output_dir / "00_input_copy"
    input_copy_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(input_zip, input_copy_dir / input_zip.name)

    # --- Stage 1: extract to an immutable raw copy ---
    raw_dir = output_dir / "01_raw_immutable"
    io_utils.safe_extract_zip(input_zip, raw_dir)
    bundle_root = _find_bundle_root(raw_dir)

    source_dir = bundle_root / "source"
    derived_dir = bundle_root / "derived"

    html_path = io_utils.find_file(source_dir, ".html")
    if html_path is None:
        raise FileNotFoundError(f"No .html snapshot found under {source_dir}")

    raw_original_zip = source_dir / "raw-original.zip"
    raw_original_extract_dir = raw_dir / "_raw_original_extracted"
    departments_raw: list[dict[str, Any]] = []
    if raw_original_zip.exists():
        io_utils.safe_extract_zip(raw_original_zip, raw_original_extract_dir)
        dept_path = io_utils.find_file(raw_original_extract_dir, "departments.jsonl")
        if dept_path is not None:
            departments_raw = io_utils.read_jsonl(dept_path)

    directory_people = io_utils.read_jsonl(derived_dir / "directory_people.jsonl")
    faculty = io_utils.read_jsonl(derived_dir / "faculty.jsonl")
    support_staff = io_utils.read_jsonl(derived_dir / "support_staff.jsonl")
    laboratories_raw = io_utils.read_jsonl(derived_dir / "laboratories.jsonl")
    programs_raw = io_utils.read_jsonl(derived_dir / "programs.jsonl")
    hod_claims_raw = io_utils.read_jsonl(derived_dir / "hod_claims.jsonl")

    # --- Stage 2: hash integrity (hard failure on mismatch) ---
    all_content_hashes: set[str] = set()
    for group in (directory_people, faculty, support_staff, laboratories_raw, programs_raw, hod_claims_raw, departments_raw):
        for rec in group:
            h = rec.get("content_hash")
            if h:
                all_content_hashes.add(h)
    verified_hash = verify_snapshot_integrity(html_path, all_content_hashes)

    # --- Stage 3: validation (collect issues, don't stop) ---
    report = validation.ValidationReport()
    report.extend(validation.validate_departments(departments_raw))
    report.extend(validation.validate_people(directory_people))
    report.extend(validation.validate_laboratories(laboratories_raw))
    report.extend(validation.validate_programs(programs_raw))
    report.extend(validation.validate_hod_claims(hod_claims_raw))

    # cross-file invariant: faculty + support_staff ids must equal directory_people ids exactly
    fac_ss_ids = {r["id"] for r in faculty} | {r["id"] for r in support_staff}
    dp_ids = {r["id"] for r in directory_people}
    if fac_ss_ids != dp_ids:
        only_in_split = fac_ss_ids - dp_ids
        only_in_combined = dp_ids - fac_ss_ids
        report.add("ERROR", "person", None, None,
                    f"faculty+support_staff id set does not equal directory_people id set "
                    f"(only in split: {sorted(only_in_split)[:5]}, only in combined: {sorted(only_in_combined)[:5]})")

    # --- Stage 4: normalize into entities / relationships / source_observations ---
    departments = normalize.normalize_departments(departments_raw)
    people = normalize.normalize_people(directory_people)
    laboratories = normalize.normalize_laboratories(laboratories_raw)
    programs = normalize.normalize_programs(programs_raw)

    relationships = normalize.build_relationships(people, laboratories, programs)
    hod_observations = normalize.build_hod_source_observations(hod_claims_raw)
    program_conflicts = normalize.build_program_conflicts(programs)

    department_ids = {d["id"] for d in departments}
    person_ids = {p["id"] for p in people}
    laboratory_ids = {l["id"] for l in laboratories}
    program_ids = {p["id"] for p in programs}

    report.extend(validation.validate_referential_integrity(
        department_ids, person_ids, laboratory_ids, program_ids, relationships, hod_claims_raw,
    ))

    # --- Stage 5: write normalized outputs ---
    norm_dir = output_dir / "02_normalized"
    entities = {"departments": departments, "people": people, "laboratories": laboratories, "programs": programs}
    for name, records in entities.items():
        fieldnames = ENTITY_FIELDS[name]
        io_utils.write_jsonl(norm_dir / "entities" / f"{name}.jsonl", records)
        io_utils.write_csv(norm_dir / "entities" / f"{name}.csv", _stringify_for_csv(records), fieldnames)

    for name, records in relationships.items():
        fieldnames = RELATIONSHIP_FIELDS[name]
        io_utils.write_jsonl(norm_dir / "relationships" / f"{name}.jsonl", records)
        io_utils.write_csv(norm_dir / "relationships" / f"{name}.csv", _stringify_for_csv(records), fieldnames)

    io_utils.write_jsonl(norm_dir / "source_observations" / "hod_claims.jsonl", hod_observations)
    io_utils.write_csv(norm_dir / "source_observations" / "hod_claims.csv",
                        _stringify_for_csv(hod_observations), SOURCE_OBS_FIELDS["hod_claims"])
    io_utils.write_jsonl(norm_dir / "source_observations" / "program_conflicts.jsonl", program_conflicts)
    io_utils.write_csv(norm_dir / "source_observations" / "program_conflicts.csv",
                        _stringify_for_csv(program_conflicts), SOURCE_OBS_FIELDS["program_conflicts"])

    # --- Stage 6: reports ---
    counts = {
        "departments": len(departments),
        "people": len(people),
        "faculty": len(faculty),
        "support_staff": len(support_staff),
        "laboratories": len(laboratories),
        "programs": len(programs),
        "hod_claims": len(hod_observations),
        "program_conflicts": len(program_conflicts),
        "relationship_person_affiliated_with_department": len(relationships["person_affiliated_with_department"]),
        "relationship_department_has_laboratory": len(relationships["department_has_laboratory"]),
        "relationship_department_offers_program": len(relationships["department_offers_program"]),
        "validation_errors": len(report.errors()),
        "validation_warnings": len(report.warnings()),
    }

    from .hashing import sha256_file

    reports_dir = output_dir / "03_reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    manifest = {
        "pipeline_version": PACKAGE_VERSION,
        "run_at_utc": datetime.now(timezone.utc).isoformat(),
        "input_zip_name": input_zip.name,
        "input_zip_sha256": sha256_file(input_zip),
        "verified_snapshot_sha256": verified_hash,
        "counts": counts,
    }
    (reports_dir / "run_manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8")

    from .report import render_validation_report
    report_text = render_validation_report(counts=counts, report=report, verified_hash=verified_hash,
                                            html_path_name=html_path.name)
    (reports_dir / "validation_report.md").write_text(report_text, encoding="utf-8")

    return PipelineResult(
        counts=counts,
        errors=report.errors(),
        warnings=report.warnings(),
        verified_hash=verified_hash,
        output_dir=output_dir,
    )


def _stringify_for_csv(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """CSV cells must be strings/numbers, not lists/dicts/None -> ''. JSON-encode
    any list/dict values (e.g. conflicting_entity_ids) so the CSV stays one row
    per record without losing information; consumers who need structure should
    use the .jsonl sibling file instead.
    """
    out = []
    for rec in records:
        row = {}
        for k, v in rec.items():
            if isinstance(v, (list, dict)):
                row[k] = json.dumps(v, ensure_ascii=False)
            elif v is None:
                row[k] = ""
            else:
                row[k] = v
        out.append(row)
    return out
