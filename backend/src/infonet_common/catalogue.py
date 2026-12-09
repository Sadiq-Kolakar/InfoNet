"""
Entity and relationship allow-lists for the INFONET institutional graph.

This is the single source of truth for which entity types and relationship
types the API is permitted to serve.  All query builders, response
serializers, and tests must reference these sets — never hard-code type
strings in individual route handlers.
"""

from __future__ import annotations

# ── Entity type labels (Neo4j node labels after :InfonetManaged:Entity) ──

ENTITY_TYPES: frozenset[str] = frozenset({
    "Department",
    "Person",
    "Laboratory",
    "Facility",
    "Program",
    "Institution",
    "Club",
    "StudentOrganization",
    "Event",
    "Specialization",
})

# ── Approved relationship types ──
# Matches 05-Database-Design.md §3.2, including the user-confirmed IS_HOD_OF.

RELATIONSHIP_TYPES: frozenset[str] = frozenset({
    "AFFILIATED_WITH",
    "HAS_LABORATORY",
    "HAS_FACILITY",
    "OFFERS_SPECIALIZATION",
    "SPECIALIZES_IN",
    "OFFERS_PROGRAM",
    "IS_HOD_OF",
    "INSTITUTION_HAS_DEPARTMENT",
    "INSTITUTION_HAS_CLUB",
    "INSTITUTION_HAS_STUDENT_ORGANIZATION",
    "CLUB_ASSOCIATED_WITH_DEPARTMENT",
    "CLUB_HAS_COORDINATOR",
    "CLUB_ORGANIZES_EVENT",
})

# Relationship direction map: (source_label, target_label)
RELATIONSHIP_DIRECTIONS: dict[str, tuple[str, str]] = {
    "AFFILIATED_WITH":  ("Person",     "Department"),
    "HAS_LABORATORY":   ("Department", "Laboratory"),
    "HAS_FACILITY":     ("Department", "Facility"),
    "OFFERS_SPECIALIZATION": ("Department", "Specialization"),
    "SPECIALIZES_IN":   ("Person", "Specialization"),
    "OFFERS_PROGRAM":   ("Department", "Program"),
    "IS_HOD_OF":        ("Person",     "Department"),
    "INSTITUTION_HAS_DEPARTMENT": ("Institution", "Department"),
    "INSTITUTION_HAS_CLUB": ("Institution", "Club"),
    "INSTITUTION_HAS_STUDENT_ORGANIZATION": ("Institution", "StudentOrganization"),
    "CLUB_ASSOCIATED_WITH_DEPARTMENT": ("Club", "Department"),
    "CLUB_HAS_COORDINATOR": ("Club", "Person"),
    "CLUB_ORGANIZES_EVENT": ("Club", "Event"),
}

# ── Person-category values used by summary counts ──

PERSON_CATEGORY_SUPPORT_STAFF = "Support Staff"
