"""
GET /api/v1/data-quality

Returns the open data-quality items as structured objects.
Each item has a stable ID, severity, title, explanation,
entity_refs, source_refs, and navigation route.
No request-time free-form inference or fake entity IDs.
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter
from neo4j.exceptions import Neo4jError, ServiceUnavailable

from infonet_api.config import get_cached_settings
from infonet_api.db.neo4j import execute_read_query, get_driver
from infonet_api.errors import (
    DATABASE_UNAVAILABLE,
    DATA_NOT_LOADED,
    error_response,
)
from infonet_api.notes import load_project_notes
from infonet_common.catalogue import RELATIONSHIP_TYPES

logger = logging.getLogger("infonet_api.routers.data_quality")

router = APIRouter()


def _source_refs(record: dict[str, Any]) -> list[str]:
    """Return only source references explicitly stored on a record."""
    refs = record.get("source_refs") or []
    if isinstance(refs, str):
        refs = [refs]
    refs = [ref for ref in refs if isinstance(ref, str) and ref]
    for field in ("source_reference", "source_url"):
        value = record.get(field)
        if isinstance(value, str) and value and value not in refs:
            refs.append(value)
    return refs


def _pipeline_conflict_items(program_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Build conflict findings from normalized rows carrying a conflict group."""
    grouped: dict[str, list[dict[str, Any]]] = {}
    for program in program_rows:
        conflict_group = program.get("conflict_group")
        if conflict_group:
            grouped.setdefault(conflict_group, []).append(program)

    items = []
    for conflict_group, members in sorted(grouped.items()):
        conflicting_fields = {
            field: sorted(
                {member.get(field) for member in members},
                key=lambda value: "" if value is None else str(value),
            )
            for field in ("level", "duration", "intake", "intake_count")
            if len({member.get(field) for member in members}) > 1
        }
        if not conflicting_fields:
            continue
        member_ids = [member["id"] for member in members if member.get("id")]
        if len(member_ids) < 2:
            continue
        program_name = next((member.get("name") for member in members if member.get("name")), conflict_group)
        message = "Normalized program records in this conflict group contain different recorded values; no value has been reconciled."
        source_refs = list(dict.fromkeys(
            ref
            for member in members
            for ref in _source_refs(member)
        ))
        items.append({
            "id": f"DQI-02:{conflict_group}",
            "kind": "conflict",
            "origin": "normalized_pipeline_records",
            "severity": "high",
            "title": f"Unresolved program conflict: {program_name}",
            "summary": message,
            "explanation": message,
            "entity_refs": member_ids,
            "source_refs": source_refs,
            "route": f"/entities/{member_ids[0]}",
            "details": {
                "conflict_group": conflict_group,
                "program_name": program_name,
                "conflicting_entity_ids": member_ids,
                "conflicting_fields": conflicting_fields,
                "resolution_status": "unresolved_preserved_both",
            },
        })
    return items


def _project_note_items(
    notes: list[dict[str, Any]],
    program_rows: list[dict[str, Any]],
    department_rows: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Join maintained notes to matching live entities; never emit an orphan note."""
    items: list[dict[str, Any]] = []
    for note in notes:
        note_id = note.get("id")
        applies_to = note.get("applies_to") or {}
        note_kind = note.get("kind")
        if not note_id or not note.get("text"):
            continue

        if note_kind == "program_provenance" and applies_to.get("entity_type") == "Program":
            target_name = applies_to.get("name")
            if not isinstance(target_name, str) or not target_name:
                continue
            matches = [row for row in program_rows if row.get("name") == target_name and row.get("id")]
            for program in matches:
                items.append({
                    "id": f"DQI-03:{note_id}:{program['id']}",
                    "kind": "provenance_gap",
                    "origin": "project_note",
                    "severity": "medium",
                    "title": "Program provenance observation",
                    "summary": note["text"],
                    "explanation": note["text"],
                    "entity_refs": [program["id"]],
                    "source_refs": _source_refs(note),
                    "route": f"/entities/{program['id']}",
                    "details": {"note_id": note_id, "program_name": target_name},
                })

        elif note_kind == "summary_vs_table" and applies_to.get("entity_type") == "Department":
            quotes = [quote for quote in note.get("quotes", []) if isinstance(quote, str) and quote]
            if not quotes:
                continue
            for department in department_rows:
                description = department.get("description") or ""
                target_name = applies_to.get("name")
                if target_name and department.get("name") != target_name:
                    continue
                if not department.get("id") or not all(quote in description for quote in quotes):
                    continue
                programs = department.get("programs") or []
                items.append({
                    "id": f"DQI-05:{note_id}:{department['id']}",
                    "kind": "summary_vs_table",
                    "origin": "project_note",
                    "severity": "medium",
                    "title": "Department source note requires reconciliation",
                    "summary": note["text"],
                    "explanation": note["text"],
                    "entity_refs": [department["id"], *[p["id"] for p in programs if p.get("id")]],
                    "source_refs": _source_refs(note),
                    "route": f"/entities/{department['id']}",
                    "details": {
                        "note_id": note_id,
                        "department_id": department["id"],
                        "department_name": department.get("name"),
                        "description": description,
                        "quotes": quotes,
                        "program_count": len(programs),
                        "program_ids": [p["id"] for p in programs if p.get("id")],
                    },
                })
    return items


def _db_available() -> bool:
    driver = get_driver()
    if driver is None:
        return False
    try:
        driver.verify_connectivity()
        return True
    except (ServiceUnavailable, Neo4jError):
        return False


def _data_loaded(database: str, timeout: int) -> bool:
    rows = execute_read_query(
        "MATCH (n:InfonetManaged:Entity) RETURN count(n) AS cnt",
        database=database,
        timeout=timeout,
    )
    return bool(rows and rows[0]["cnt"] > 0)


@router.get("/data-quality")
async def data_quality():
    """Return unresolved source findings and dynamically counted review links."""
    settings = get_cached_settings()

    if not _db_available():
        return error_response(503, DATABASE_UNAVAILABLE, "Neo4j is unavailable.")

    try:
        db = settings.neo4j_database
        timeout = settings.infonet_query_timeout_s

        if not _data_loaded(db, timeout):
            return error_response(503, DATA_NOT_LOADED, "No INFONET data loaded.")

        # Count only actual inferred links as inferred. Confirmation state does
        # not depend on independent source verification.
        rel_counts = execute_read_query(
            "MATCH (a:InfonetManaged:Entity)-[r]->(b:InfonetManaged:Entity) "
            "WHERE type(r) IN $relationship_types "
            "RETURN count(r) AS total, "
            "       count(CASE WHEN r.confirmation_source = 'user_confirmed' THEN 1 END) AS user_confirmed, "
            "       count(CASE WHEN r.confidence_status STARTS WITH 'inferred_' THEN 1 END) AS inferred, "
            "       count(CASE WHEN coalesce(r.confirmation_source, '') <> 'user_confirmed' AND coalesce(r.source_acceptance_status, '') <> 'accepted_official_source' AND coalesce(r.review_status, '') <> 'not_required' AND (r.confidence_status ENDS WITH '_needs_review' OR r.verification_status = 'source_observation_needs_review') THEN 1 END) AS needs_review, "
            "       collect(DISTINCT CASE WHEN coalesce(r.confirmation_source, '') <> 'user_confirmed' AND coalesce(r.source_acceptance_status, '') <> 'accepted_official_source' AND coalesce(r.review_status, '') <> 'not_required' AND (r.confidence_status ENDS WITH '_needs_review' OR r.verification_status = 'source_observation_needs_review') THEN a.id END) AS source_ids, "
            "       collect(DISTINCT CASE WHEN coalesce(r.confirmation_source, '') <> 'user_confirmed' AND coalesce(r.source_acceptance_status, '') <> 'accepted_official_source' AND coalesce(r.review_status, '') <> 'not_required' AND (r.confidence_status ENDS WITH '_needs_review' OR r.verification_status = 'source_observation_needs_review') THEN b.id END) AS target_ids",
            parameters={"relationship_types": sorted(RELATIONSHIP_TYPES)},
            database=db,
            timeout=timeout,
        )
        total_rels = rel_counts[0]["total"] if rel_counts else 0
        user_conf_rels = rel_counts[0]["user_confirmed"] if rel_counts else 0
        inferred_rels = rel_counts[0].get("inferred", 0) if rel_counts else 0
        review_rels = rel_counts[0].get("needs_review", 0) if rel_counts else 0
        review_entity_refs = sorted({
            entity_id
            for key in ("source_ids", "target_ids")
            for entity_id in (rel_counts[0].get(key, []) if rel_counts else [])
            if entity_id
        })

        # Normalized program rows carry the pipeline's conflict_group markers.
        # Use their recorded values so this works whether or not an auxiliary
        # ProgramConflict label has been loaded into Neo4j.
        program_rows = execute_read_query(
            "MATCH (p:InfonetManaged:Entity:Program) "
            "RETURN p.id AS id, p.name AS name, p.department_id AS department_id, "
            "p.level AS level, p.duration AS duration, p.intake AS intake, "
            "p.intake_count AS intake_count, p.conflict_group AS conflict_group, "
            "p.source_url AS source_url "
            "ORDER BY p.name, p.id",
            database=db,
            timeout=timeout,
        ) or []
        items = _pipeline_conflict_items(program_rows)

        # Maintained notes are evidence only when their target still exists in
        # the live graph. In particular, this excludes orphan notes and the
        # historical HOD note, which is deliberately not an open finding.
        project_notes = load_project_notes() or []
        relevant_notes = [
            note for note in project_notes
            if note.get("kind") in {"program_provenance", "summary_vs_table"}
        ]
        department_rows: list[dict[str, Any]] = []
        if relevant_notes:
            department_rows = execute_read_query(
                "MATCH (d:InfonetManaged:Entity:Department) "
                "RETURN d.id AS id, d.name AS name, d.description AS description "
                "ORDER BY d.name, d.id",
                database=db,
                timeout=timeout,
            ) or []
            programs_by_department: dict[str, list[dict[str, Any]]] = {}
            for program in program_rows:
                department_id = program.get("department_id")
                if department_id:
                    programs_by_department.setdefault(department_id, []).append(program)
            for department in department_rows:
                department["programs"] = programs_by_department.get(department.get("id"), [])
        items.extend(_project_note_items(relevant_notes, program_rows, department_rows))

        if review_rels > 0:
            review_summary = (
                f"{review_rels} of {total_rels} approved relationships have source or inferred statuses requiring review. "
                f"{user_conf_rels} relationships are explicitly user-confirmed."
            )
            items.append({
                "id": "DQI-04",
                "kind": "relationship_review",
                "origin": "live_graph",
                "severity": "low",
                "title": "Relationships needing review",
                "summary": review_summary,
                "explanation": review_summary,
                "entity_refs": review_entity_refs,
                "source_refs": [],
                "route": "/graph",
                "details": {
                    "relationships_total": total_rels,
                    "relationships_inferred": inferred_rels,
                    "relationships_needing_review": review_rels,
                    "relationships_user_confirmed": user_conf_rels,
                },
            })

        return {
            "items": items,
            "total": len(items),
        }

    except (ServiceUnavailable, Neo4jError) as exc:
        logger.warning("Data quality query failed: %s", exc.__class__.__name__)
        return error_response(503, DATABASE_UNAVAILABLE, "Database query failed.")
