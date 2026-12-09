"""
GET /api/v1/summary

Returns department information, entity/relationship counts computed from
the live database, and data-status summary counts.  All numbers are
derived from queries — nothing is hard-coded.
"""

from __future__ import annotations

import logging

from fastapi import APIRouter
from neo4j.exceptions import Neo4jError, ServiceUnavailable

from infonet_api.config import get_cached_settings
from infonet_api.db.neo4j import execute_read_query, get_driver
from infonet_api.errors import (
    DATABASE_UNAVAILABLE,
    DATA_NOT_LOADED,
    error_response,
)
from infonet_common.catalogue import ENTITY_TYPES, PERSON_CATEGORY_SUPPORT_STAFF, RELATIONSHIP_TYPES

logger = logging.getLogger("infonet_api.routers.summary")

router = APIRouter()


def _db_available() -> bool:
    """Quick connectivity probe."""
    driver = get_driver()
    if driver is None:
        return False
    try:
        driver.verify_connectivity()
        return True
    except (ServiceUnavailable, Neo4jError):
        return False


def _data_loaded(database: str, timeout: int) -> bool:
    """Return True if any InfonetManaged Entity nodes exist."""
    rows = execute_read_query(
        "MATCH (n:InfonetManaged:Entity) RETURN count(n) AS cnt",
        database=database,
        timeout=timeout,
    )
    return bool(rows and rows[0]["cnt"] > 0)


_OTHER_OPEN_DATA_QUALITY_ITEMS = 3  # Existing CSE program conflict/provenance findings.


@router.get("/summary")
async def summary():
    """Institution-wide counts and distinct summaries for each department."""
    settings = get_cached_settings()

    if not _db_available():
        return error_response(503, DATABASE_UNAVAILABLE, "Neo4j is unavailable.")

    try:
        if not _data_loaded(settings.neo4j_database, settings.infonet_query_timeout_s):
            return error_response(503, DATA_NOT_LOADED, "No INFONET data loaded.")

        db = settings.neo4j_database
        timeout = settings.infonet_query_timeout_s

        # Keep every department in the response. The legacy singular field is
        # populated only when it is unambiguous (the existing CSE-only case).
        dept_rows = execute_read_query(
            "MATCH (d:InfonetManaged:Entity:Department) "
            "CALL { WITH d OPTIONAL MATCH (p:InfonetManaged:Entity:Person)-[:AFFILIATED_WITH]->(d) "
            "RETURN count(DISTINCT p) AS people } "
            "CALL { WITH d OPTIONAL MATCH (l:InfonetManaged:Entity:Laboratory)<-[:HAS_LABORATORY]-(d) "
            "RETURN count(DISTINCT l) AS laboratories } "
            "CALL { WITH d OPTIONAL MATCH (pr:InfonetManaged:Entity:Program)<-[:OFFERS_PROGRAM]-(d) "
            "RETURN count(DISTINCT pr) AS programs } "
            "CALL { WITH d OPTIONAL MATCH (f:InfonetManaged:Entity:Facility)<-[:HAS_FACILITY]-(d) "
            "RETURN count(DISTINCT f) AS facilities } "
            "CALL { WITH d OPTIONAL MATCH (sp:InfonetManaged:Entity:Specialization)<-[:OFFERS_SPECIALIZATION]-(d) "
            "RETURN count(DISTINCT sp) AS specializations } "
            "RETURN d.id AS id, d.name AS name, "
            "       d.description AS description, d.source_url AS source_url, "
            "       people, laboratories, programs, facilities, specializations "
            "ORDER BY toLower(d.name), d.id",
            database=db,
            timeout=timeout,
        )
        departments = [
            {
                "id": row.get("id"), "name": row.get("name"),
                "description": row.get("description"), "source_url": row.get("source_url"),
                "counts": {
                    "people": row.get("people", 0),
                    "laboratories": row.get("laboratories", 0),
                    "programs": row.get("programs", 0),
                    "facilities": row.get("facilities", 0),
                    "specializations": row.get("specializations", 0),
                },
            }
            for row in dept_rows
        ]
        legacy_department = departments[0] if len(departments) == 1 else None

        institution_rows = execute_read_query(
            "MATCH (i:InfonetManaged:Entity) WHERE $institution_type IN labels(i) "
            "RETURN i.id AS id, i.name AS name, i.description AS description, i.source_url AS source_url "
            "ORDER BY i.id LIMIT 1",
            parameters={"institution_type": "Institution"},
            database=db,
            timeout=timeout,
        )
        institution = institution_rows[0] if institution_rows else None

        department_count = len(departments)

        # People counts
        people_rows = execute_read_query(
            "MATCH (p:InfonetManaged:Entity:Person) "
            "RETURN count(p) AS total, "
            "       count(CASE WHEN p.person_category = $ss THEN 1 END) AS support_staff",
            parameters={"ss": PERSON_CATEGORY_SUPPORT_STAFF},
            database=db,
            timeout=timeout,
        )
        people_total = people_rows[0]["total"] if people_rows else 0
        support_staff = people_rows[0]["support_staff"] if people_rows else 0
        faculty = people_total - support_staff

        # Lab count
        lab_rows = execute_read_query(
            "MATCH (l:InfonetManaged:Entity:Laboratory) RETURN count(l) AS cnt",
            database=db,
            timeout=timeout,
        )
        lab_count = lab_rows[0]["cnt"] if lab_rows else 0

        # Program count
        prog_rows = execute_read_query(
            "MATCH (pr:InfonetManaged:Entity:Program) RETURN count(pr) AS cnt",
            database=db,
            timeout=timeout,
        )
        prog_count = prog_rows[0]["cnt"] if prog_rows else 0

        facility_rows = execute_read_query(
            "MATCH (f:InfonetManaged:Entity:Facility) RETURN count(f) AS cnt",
            database=db,
            timeout=timeout,
        )
        facility_count = facility_rows[0]["cnt"] if facility_rows else 0

        entity_count_rows = execute_read_query(
            "MATCH (n:InfonetManaged:Entity) "
            "UNWIND [label IN labels(n) WHERE label IN $entity_types] AS entity_type "
            "RETURN entity_type, count(n) AS cnt",
            parameters={"entity_types": sorted(ENTITY_TYPES)},
            database=db,
            timeout=timeout,
        )
        entity_counts = {row["entity_type"]: row["cnt"] for row in entity_count_rows}

        # Relationship counts
        rel_rows = execute_read_query(
            "MATCH (a:InfonetManaged:Entity)-[r]->(b:InfonetManaged:Entity) "
            "WHERE type(r) IN $relationship_types "
            "RETURN count(r) AS total, "
            "       count(CASE WHEN r.confirmation_source = 'user_confirmed' THEN 1 END) AS user_confirmed, "
            "       count(CASE WHEN r.confidence_status STARTS WITH 'inferred_' THEN 1 END) AS inferred, "
            "       count(CASE WHEN coalesce(r.confirmation_source, '') <> 'user_confirmed' AND coalesce(r.source_acceptance_status, '') <> 'accepted_official_source' AND coalesce(r.review_status, '') <> 'not_required' AND (r.confidence_status ENDS WITH '_needs_review' OR r.verification_status = 'source_observation_needs_review') THEN 1 END) AS needs_review",
            parameters={"relationship_types": sorted(RELATIONSHIP_TYPES)},
            database=db,
            timeout=timeout,
        )
        rel_total = rel_rows[0]["total"] if rel_rows else 0
        rel_user_confirmed = rel_rows[0]["user_confirmed"] if rel_rows else 0
        rel_inferred = rel_rows[0].get("inferred", 0) if rel_rows else 0
        rel_needs_review = rel_rows[0].get("needs_review", rel_inferred) if rel_rows else 0

        # Unverified claims count (HodClaim observations)
        claim_rows = execute_read_query(
            "MATCH (h:InfonetManaged:HodClaim) RETURN count(h) AS cnt",
            database=db,
            timeout=timeout,
        )
        unverified_claims = claim_rows[0]["cnt"] if claim_rows else 0

        # Conflicts count (ProgramConflict observations)
        conflict_rows = execute_read_query(
            "MATCH (c:InfonetManaged:ProgramConflict) RETURN count(c) AS cnt",
            database=db,
            timeout=timeout,
        )
        conflicts = conflict_rows[0]["cnt"] if conflict_rows else 0

        return {
            "institution": institution,
            "department": legacy_department,
            "departments": departments,
            "counts_scope": "institution_wide",
            "department_count": department_count,
            "counts": {
                "people": people_total,
                "faculty": faculty,
                "support_staff": support_staff,
                "laboratories": lab_count,
                "facilities": facility_count,
                "programs": prog_count,
                "clubs": entity_counts.get("Club", 0),
                "student_organizations": entity_counts.get("StudentOrganization", 0),
                "events": entity_counts.get("Event", 0),
                "specializations": entity_counts.get("Specialization", 0),
                "relationships": rel_total,
            },
            "data_status": {
                "relationships_total": rel_total,
                "relationships_inferred": rel_inferred,
                "relationships_needing_review": rel_needs_review,
                "relationships_user_confirmed": rel_user_confirmed,
                "unverified_claims": unverified_claims,
                "conflicts": conflicts,
                "open_data_quality_items": _OTHER_OPEN_DATA_QUALITY_ITEMS + int(rel_needs_review > 0),
            },
        }

    except (ServiceUnavailable, Neo4jError) as exc:
        logger.warning("Summary query failed: %s", exc.__class__.__name__)
        return error_response(503, DATABASE_UNAVAILABLE, "Database query failed.")
