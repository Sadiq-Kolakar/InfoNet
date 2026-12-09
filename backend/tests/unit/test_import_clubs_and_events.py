"""Unit tests for the clubs, student organizations, and events Neo4j import."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "backend" / "scripts"))

from import_clubs_and_events import (  # noqa: E402
    allocate_relationship_ids,
    build_import_plan,
    load_dataset,
)


def _baseline_snapshot() -> dict:
    return {
        "institution": {"id": "INST-000001", "name": "Siddaganga Institute of Technology"},
        "entities": {
            "INST-000001": {"id": "INST-000001", "name": "Siddaganga Institute of Technology", "labels": ["Entity", "InfonetManaged", "Institution"]},
            "DEPT-9d979a8ef1d6": {"id": "DEPT-9d979a8ef1d6", "name": "Computer Science & Engineering", "labels": ["Entity", "InfonetManaged", "Department"]},
        },
        "observations": {},
        "existing_rel_ids": {f"REL-{i:06d}" for i in range(1, 18)},
        "existing_edges": set(),
    }


def test_load_dataset_classification_and_exclusions() -> None:
    ds = load_dataset()
    assert len(ds["organizations"]) == 40
    assert len(ds["events"]) == 10
    assert len(ds["observations"]) == 6
    assert len(ds["event_rels"]) == 9
    assert len(ds["skipped_rels"]) == 1
    assert ds["skipped_rels"][0]["id"] == "rel_corsit_department"


def test_build_import_plan_allocates_49_unique_rel_ids_and_passes() -> None:
    ds = load_dataset()
    plan = build_import_plan(ds, _baseline_snapshot())
    assert plan["all_valid"] is True
    assert plan["totals"]["clubs"] == 38
    assert plan["totals"]["student_organizations"] == 2
    assert len(plan["rels_to_create"]) == 49
    assert plan["rels_to_create"][0]["rel_id"] == "REL-000018"
    assert plan["rels_to_create"][-1]["rel_id"] == "REL-000066"


def test_build_import_plan_stops_on_conflicting_existing_entity() -> None:
    ds = load_dataset()
    snap = _baseline_snapshot()
    snap["entities"]["sit_org_robotics_club"] = {
        "id": "sit_org_robotics_club",
        "name": "Different Conflicting Name",
        "labels": ["Entity", "InfonetManaged", "Club"],
    }
    plan = build_import_plan(ds, snap)
    assert plan["all_valid"] is False
    assert len(plan["conflicts"]) == 1


def test_allocate_relationship_ids_handles_gaps() -> None:
    existing = {"REL-000017", "REL-000019"}
    assert allocate_relationship_ids(existing, 2) == ["REL-000020", "REL-000021"]
