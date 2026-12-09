"""Deterministic normalization for institution-wide source domains.

This module deliberately sits beside the Stage-1 CSE recovery-bundle pipeline:
the legacy :func:`sitkg_pipeline.pipeline.run` contract remains unchanged.  A
future source adapter can supply records from CSE, ECE, ISE, or institutional
organizations here without turning source observations into asserted facts.
"""
from __future__ import annotations

from collections import defaultdict
from typing import Any, Iterable


ENTITY_TYPES = frozenset({
    "Institution", "Department", "Person", "Program", "Laboratory",
    "Club", "StudentOrganization", "Event", "Specialization",
})

# Existing relationship names are retained where they already express the
# semantics.  The additional names have no equivalent in the CSE-only graph.
RELATIONSHIP_DIRECTIONS = {
    "AFFILIATED_WITH": ("Person", "Department"),
    "HAS_LABORATORY": ("Department", "Laboratory"),
    "OFFERS_PROGRAM": ("Department", "Program"),
    "IS_HOD_OF": ("Person", "Department"),
    "INSTITUTION_HAS_DEPARTMENT": ("Institution", "Department"),
    "INSTITUTION_HAS_CLUB": ("Institution", "Club"),
    "CLUB_ASSOCIATED_WITH_DEPARTMENT": ("Club", "Department"),
    "CLUB_HAS_COORDINATOR": ("Club", "Person"),
    "CLUB_ORGANIZES_EVENT": ("Club", "Event"),
}

REQUIRED_PROVENANCE = frozenset({
    "source_reference", "source_observation", "source_domain",
    "verification_status", "original_source_value",
})


def _clean(value: Any) -> str:
    return " ".join(str(value or "").casefold().split())


def normalize_institutional_records(
    entities: Iterable[dict[str, Any]], relationships: Iterable[dict[str, Any]],
) -> dict[str, list[dict[str, Any]]]:
    """Validate and normalize already-extracted institutional records.

    The caller owns extraction and IDs.  Uncertain affiliations must be emitted
    as source observations or relationships with their supplied verification
    status; this function never infers a department from ``source_domain``.
    """
    normalized_entities: list[dict[str, Any]] = []
    ids: set[str] = set()
    for raw in entities:
        entity = dict(raw)
        entity_id = entity.get("id")
        entity_type = entity.get("type")
        if not entity_id or not isinstance(entity_id, str):
            raise ValueError("entity id is required")
        if entity_id in ids:
            raise ValueError(f"duplicate entity id: {entity_id}")
        if entity_type not in ENTITY_TYPES:
            raise ValueError(f"unsupported entity type for {entity_id}: {entity_type!r}")
        missing = sorted(key for key in REQUIRED_PROVENANCE if not entity.get(key))
        if missing:
            raise ValueError(f"entity {entity_id} missing provenance: {', '.join(missing)}")
        # An association is intentionally optional and is never derived from
        # source ownership. It remains absent unless evidence supplied it.
        entity.setdefault("associated_department_id", None)
        normalized_entities.append(entity)
        ids.add(entity_id)

    normalized_entities.sort(key=lambda item: item["id"])
    entity_type_by_id = {item["id"]: item["type"] for item in normalized_entities}

    normalized_relationships: list[dict[str, Any]] = []
    relationship_ids: set[str] = set()
    for raw in relationships:
        rel = dict(raw)
        rel_id = rel.get("id")
        relationship_type = rel.get("relationship_type")
        source_id = rel.get("source_id")
        target_id = rel.get("target_id")
        if not rel_id or not isinstance(rel_id, str):
            raise ValueError("relationship id is required")
        if rel_id in relationship_ids:
            raise ValueError(f"duplicate relationship id: {rel_id}")
        if relationship_type not in RELATIONSHIP_DIRECTIONS:
            raise ValueError(f"unsupported relationship type: {relationship_type!r}")
        if source_id not in entity_type_by_id or target_id not in entity_type_by_id:
            raise ValueError(f"relationship {rel_id} has an unknown endpoint")
        expected = RELATIONSHIP_DIRECTIONS[relationship_type]
        actual = (entity_type_by_id[source_id], entity_type_by_id[target_id])
        if actual != expected:
            raise ValueError(
                f"relationship {rel_id} endpoints {actual!r} do not match {expected!r}"
            )
        missing = sorted(key for key in REQUIRED_PROVENANCE if not rel.get(key))
        if missing:
            raise ValueError(f"relationship {rel_id} missing provenance: {', '.join(missing)}")
        normalized_relationships.append(rel)
        relationship_ids.add(rel_id)
    normalized_relationships.sort(key=lambda item: item["id"])

    # Candidates are observations, not automated merges.  Cross-domain identity
    # must be reviewed before records are linked or deduplicated.
    by_identity: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for entity in normalized_entities:
        key = (entity["type"], _clean(entity.get("name")))
        if key[1]:
            by_identity[key].append(entity)
    duplicates = []
    for (entity_type, normalized_name), members in sorted(by_identity.items()):
        domains = {member["source_domain"] for member in members}
        if len(members) > 1 and len(domains) > 1:
            duplicates.append({
                "id": f"DUPLICATE-{entity_type.upper()}-{normalized_name}",
                "entity_type": entity_type,
                "normalized_name": normalized_name,
                "candidate_entity_ids": sorted(member["id"] for member in members),
                "source_domains": sorted(domains),
                "resolution_status": "needs_review_preserved_separately",
            })
    return {
        "entities": normalized_entities,
        "relationships": normalized_relationships,
        "duplicate_candidates": duplicates,
    }
