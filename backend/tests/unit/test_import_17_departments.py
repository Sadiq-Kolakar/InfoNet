"""Unit tests for the 17-department import plan and validation logic."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "backend" / "scripts"))

from import_17_departments import (  # noqa: E402
    TARGET_DEPARTMENTS,
    allocate_relationship_ids,
    build_import_plan,
)


def _baseline_snapshot() -> dict:
    return {
        "institution": {"id": "INST-000001", "name": "Siddaganga Institute of Technology"},
        "departments": [
            {
                "id": "DEPT-9d979a8ef1d6",
                "name": "Computer Science & Engineering",
                "description": "Existing CSE narrative.",
                "source_url": "https://sit.ac.in/best-engineering-college-in-bangalore-for-computer-science/",
                "rel_ids": ["REL-000001"],
            },
            {
                "id": "DEPT-ece-sit",
                "name": "Electronics and Communication Engineering",
                "description": None,
                "source_url": "https://sit.ac.in/best-electronics-and-communication-engineering-in-bangalore/",
                "rel_ids": ["REL-000002"],
            },
            {
                "id": "DEPT-ise-sit",
                "name": "Information Science and Engineering",
                "description": "Department name taken from the project brief; not stated inside any ISE input file.",
                "source_url": None,
                "rel_ids": ["REL-000003"],
            },
        ],
        "entity_ids": {"INST-000001", "DEPT-9d979a8ef1d6", "DEPT-ece-sit", "DEPT-ise-sit"},
        "relationship_ids": {"REL-000001", "REL-000002", "REL-000003"},
    }


def test_target_list_has_17_unique_departments_without_aiml_or_aids() -> None:
    names = [d.name for d in TARGET_DEPARTMENTS]
    assert len(names) == 17
    assert len(set(names)) == 17
    assert all("AI" not in name for name in names)


def test_allocate_relationship_ids_skips_existing_ids() -> None:
    existing = {"REL-000001", "REL-000002", "REL-000003", "REL-000005"}
    allocated = allocate_relationship_ids(existing, 3)
    assert allocated == ["REL-000006", "REL-000007", "REL-000008"]


def test_build_import_plan_passes_all_validations_and_preserves_cse() -> None:
    plan = build_import_plan(_baseline_snapshot())
    assert plan["all_valid"] is True
    assert plan["final_department_count"] == 17
    assert len(plan["to_create"]) == 14
    assert len(plan["rels_to_create"]) == 14
    updated_ids = {u["id"] for u in plan["to_update"]}
    assert updated_ids == {"DEPT-ece-sit", "DEPT-ise-sit"}
    assert "DEPT-9d979a8ef1d6" not in updated_ids


def test_build_import_plan_fails_if_institution_missing() -> None:
    snap = _baseline_snapshot()
    snap["institution"] = None
    plan = build_import_plan(snap)
    assert plan["all_valid"] is False
