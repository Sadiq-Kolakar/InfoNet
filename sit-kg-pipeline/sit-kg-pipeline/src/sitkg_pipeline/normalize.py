"""Transforms raw/derived recovery-bundle records into three separated output
families:

- entities: Department, Person, Laboratory, Program (one row per real-world thing)
- relationships: edges only (ids + confidence_status), no embedded entity data
- source_observations: claims that must NOT be silently promoted to fact
  (HOD claims, conflicting program observations)

Everything here is pure (no I/O) and deterministic: given the same input records
in the same order, output ids and ordering are identical, which is what the
idempotency test checks.
"""
from __future__ import annotations

from typing import Any

CATEGORY_TO_PERSON_CATEGORY = {
    "Professors": "Professor",
    "Associate Professors": "Associate Professor",
    "Assistant Professors": "Assistant Professor",
    "Support Staff": "Support Staff",
}


def normalize_departments(raw_departments: list[dict[str, Any]]) -> list[dict[str, Any]]:
    entities = []
    for d in raw_departments:
        entities.append({
            "id": d["id"],
            "name": d.get("name"),
            "description": d.get("description"),
            "source_url": d.get("department_page_url") or d.get("source_url"),
            "content_hash": d.get("content_hash"),
        })
    entities.sort(key=lambda r: r["id"])
    return entities


def normalize_people(directory_people: list[dict[str, Any]]) -> list[dict[str, Any]]:
    entities = []
    for p in directory_people:
        category = p.get("directory_category")
        entities.append({
            "id": p["id"],
            "name": p.get("name"),
            "role_title": p.get("role_title"),
            "directory_category": category,
            "person_category": CATEGORY_TO_PERSON_CATEGORY.get(category, category),
            "resume_url": p.get("resume_url"),
            "department_id": p.get("department_id"),
            "department_link_status": p.get("department_link_status"),
            "extraction_status": p.get("extraction_status"),
            "source_url": p.get("source_url"),
            "source_section": p.get("source_section"),
            "source_evidence": p.get("source_evidence"),
            "content_hash": p.get("content_hash"),
        })
    entities.sort(key=lambda r: r["id"])
    return entities


def normalize_laboratories(lab_records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    entities = []
    for lab in lab_records:
        entities.append({
            "id": lab["id"],
            "name": lab.get("name"),
            "department_id": lab.get("department_id"),
            "department_link_status": lab.get("department_link_status"),
            "extraction_method": lab.get("extraction_method"),
            "extraction_status": lab.get("extraction_status"),
            "source_url": lab.get("source_url"),
            "source_section": lab.get("source_section"),
            "content_hash": lab.get("content_hash"),
        })
    entities.sort(key=lambda r: r["id"])
    return entities


def _normalize_program_name(name: str | None) -> str:
    return (name or "").strip().lower()


def normalize_programs(program_records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Normalize program rows and tag conflicting duplicates with a shared
    conflict_group id. Conflicting = same normalized name, different level
    and/or duration and/or intake. Both rows are kept -- this function never
    merges or reconciles them (the bundle's own report says this is intentional).
    """
    entities = []
    for prog in program_records:
        entities.append({
            "id": prog["id"],
            "name": prog.get("name"),
            "level": prog.get("level"),
            "intake": prog.get("intake"),
            "intake_count": prog.get("intake_count"),
            "duration": prog.get("duration"),
            "department_id": prog.get("department_id"),
            "department_link_status": prog.get("department_link_status"),
            "extraction_method": prog.get("extraction_method"),
            "extraction_status": prog.get("extraction_status"),
            "source_url": prog.get("source_url"),
            "source_section": prog.get("source_section"),
            "source_evidence": prog.get("source_evidence"),
            "content_hash": prog.get("content_hash"),
            "conflict_group": None,
        })
    entities.sort(key=lambda r: r["id"])

    # group by normalized name
    by_name: dict[str, list[dict[str, Any]]] = {}
    for e in entities:
        by_name.setdefault(_normalize_program_name(e["name"]), []).append(e)

    group_counter = 0
    for name, group in sorted(by_name.items()):
        if len(group) < 2:
            continue
        distinguishing = {(g["level"], g["duration"], g["intake"]) for g in group}
        if len(distinguishing) <= 1:
            # same name, identical level/duration/intake -- true duplicate, not a conflict.
            # Left as-is (both rows preserved); flagged separately by the caller if needed.
            continue
        group_counter += 1
        conflict_id = f"PROG-CONFLICT-{group_counter:03d}"
        for g in group:
            g["conflict_group"] = conflict_id

    return entities


def build_program_conflicts(programs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Source-observation records describing each conflict_group found by
    normalize_programs: which entities conflict and on which fields.
    """
    groups: dict[str, list[dict[str, Any]]] = {}
    for p in programs:
        if p["conflict_group"]:
            groups.setdefault(p["conflict_group"], []).append(p)

    observations = []
    for conflict_id, members in sorted(groups.items()):
        members_sorted = sorted(members, key=lambda m: m["id"])
        conflicting_fields = {}
        for fname in ("level", "duration", "intake", "intake_count"):
            values = sorted({str(m.get(fname)) for m in members_sorted}, key=str)
            if len(values) > 1:
                conflicting_fields[fname] = values
        observations.append({
            "id": conflict_id,
            "program_name": members_sorted[0]["name"],
            "conflicting_entity_ids": [m["id"] for m in members_sorted],
            "conflicting_fields": conflicting_fields,
            "resolution_status": "unresolved_preserved_both",
        })
    return observations


def build_hod_source_observations(hod_claims: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Pass HOD claims through unchanged except for an explicit, loud flag that
    this claim was NOT promoted into a relationship/graph edge anywhere in this
    pipeline's output. A downstream consumer that wants to treat a claim as fact
    must make that decision explicitly, outside this pipeline.
    """
    observations = []
    for claim in hod_claims:
        observations.append({
            "id": claim["id"],
            "department_id": claim.get("department_id"),
            "person_name": claim.get("person_name"),
            "claim_type": claim.get("claim_type"),
            "claim_status": claim.get("claim_status"),
            "role_title": claim.get("role_title"),
            "source_url": claim.get("source_url"),
            "source_section": claim.get("source_section"),
            "source_evidence": claim.get("source_evidence"),
            "content_hash": claim.get("content_hash"),
            "claim_promoted_to_relationship": False,
        })
    observations.sort(key=lambda r: r["id"])
    return observations


def build_relationships(
    people: list[dict[str, Any]],
    laboratories: list[dict[str, Any]],
    programs: list[dict[str, Any]],
) -> dict[str, list[dict[str, Any]]]:
    person_dept = []
    for p in sorted(people, key=lambda r: r["id"]):
        person_dept.append({
            "id": f"REL-PERSON-DEPT-{p['id']}",
            "relationship_type": "AFFILIATED_WITH",
            "person_id": p["id"],
            "department_id": p["department_id"],
            "confidence_status": p["department_link_status"],
            "source_url": p["source_url"],
        })

    dept_lab = []
    for lab in sorted(laboratories, key=lambda r: r["id"]):
        dept_lab.append({
            "id": f"REL-DEPT-LAB-{lab['id']}",
            "relationship_type": "HAS_LABORATORY",
            "department_id": lab["department_id"],
            "laboratory_id": lab["id"],
            "confidence_status": lab["department_link_status"],
            "source_url": lab["source_url"],
        })

    dept_program = []
    for prog in sorted(programs, key=lambda r: r["id"]):
        dept_program.append({
            "id": f"REL-DEPT-PROG-{prog['id']}",
            "relationship_type": "OFFERS_PROGRAM",
            "department_id": prog["department_id"],
            "program_id": prog["id"],
            "confidence_status": prog["department_link_status"],
            "source_url": prog["source_url"],
        })

    return {
        "person_affiliated_with_department": person_dept,
        "department_has_laboratory": dept_lab,
        "department_offers_program": dept_program,
    }
