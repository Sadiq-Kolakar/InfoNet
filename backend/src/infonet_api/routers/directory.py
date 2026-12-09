"""Institution-wide entity directory without label-specific API duplication."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Query
from neo4j.exceptions import Neo4jError, ServiceUnavailable

from infonet_api.config import get_cached_settings
from infonet_api.db.neo4j import execute_read_query, get_driver
from infonet_api.errors import DATABASE_UNAVAILABLE, DATA_NOT_LOADED, INVALID_PARAMETER, error_response
from infonet_common.catalogue import ENTITY_TYPES
from infonet_common.status_mapping import map_entity_display_code

router = APIRouter()


def _available() -> bool:
    driver = get_driver()
    if driver is None:
        return False
    try:
        driver.verify_connectivity()
        return True
    except (ServiceUnavailable, Neo4jError):
        return False


@router.get("/directory/{entity_type}")
async def directory(
    entity_type: str,
    q: str | None = Query(None),
    department_id: str | None = Query(None),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
):
    """List an allowed entity type and retain provided provenance unchanged."""
    requested_types = ["Club", "StudentOrganization"] if entity_type == "Organization" else [entity_type]
    if any(item not in ENTITY_TYPES for item in requested_types):
        return error_response(422, INVALID_PARAMETER, "Unsupported entity type.", {"entity_type": entity_type})
    if not _available():
        return error_response(503, DATABASE_UNAVAILABLE, "Neo4j is unavailable.")
    settings = get_cached_settings()
    try:
        loaded = execute_read_query(
            "MATCH (n:InfonetManaged:Entity) RETURN count(n) AS count",
            database=settings.neo4j_database, timeout=settings.infonet_query_timeout_s,
        )
        if not loaded or not loaded[0]["count"]:
            return error_response(503, DATA_NOT_LOADED, "No INFONET data loaded.")
        rows = execute_read_query(
            "MATCH (n:InfonetManaged:Entity) "
            "WITH n, [entity_type IN $entity_types WHERE entity_type IN labels(n)][0] AS canonical_type "
            "WHERE canonical_type IS NOT NULL "
            "AND ($department_id IS NULL OR coalesce(properties(n).associated_department_id, properties(n).department_id) = $department_id "
            "OR EXISTS { MATCH (n)-[:CLUB_ASSOCIATED_WITH_DEPARTMENT]-(:InfonetManaged:Entity:Department {id: $department_id}) }) "
            "AND ($q IS NULL OR toLower(coalesce(n.name, '')) CONTAINS toLower($q)) "
            "RETURN n.id AS id, n.name AS name, canonical_type, properties(n) AS props "
            "ORDER BY toLower(n.name), n.id",
            parameters={"entity_types": requested_types, "department_id": department_id, "q": q.strip() if q and q.strip() else None},
            database=settings.neo4j_database, timeout=settings.infonet_query_timeout_s,
        )
        items: list[dict[str, Any]] = []
        for row in rows[offset:offset + limit]:
            props = row.get("props") or {}
            provenance_fields = {
                "source_url", "source_url_scope", "source_section", "source_evidence",
                "evidence_note", "content_hash", "extraction_method", "extraction_status",
                "department_link_status", "pipeline_id", "source_reference", "source_domain",
                "source_observation", "original_source_value", "verification_status",
            }
            attributes = {
                key: value for key, value in props.items()
                if key not in provenance_fields | {"id", "name"}
            }
            status_value = props.get("verification_status") or props.get("extraction_status")
            raw_status = {
                key: props[key]
                for key in ("verification_status", "extraction_status", "department_link_status")
                if key in props
            }
            items.append({
                "id": row["id"], "type": row["canonical_type"], "name": row.get("name"),
                "attributes": attributes, "missing_fields": [],
                "status": {"raw": raw_status, "display_codes": [map_entity_display_code(status_value)]},
                "provenance": {key: props[key] for key in provenance_fields if key in props},
            })
        return {"items": items, "total": len(rows), "limit": limit, "offset": offset, "facets": {}}
    except (ServiceUnavailable, Neo4jError):
        return error_response(503, DATABASE_UNAVAILABLE, "Database query failed.")
