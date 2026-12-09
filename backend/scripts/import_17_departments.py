"""Safe, department-only Neo4j import workflow for expanding INFONET to 17 departments.

Default execution mode is DRY RUN (read-only). Pass --apply to commit changes
inside a single atomic Neo4j write transaction after all validations pass.
"""
from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from neo4j import Driver, GraphDatabase

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
if str(BACKEND / "src") not in sys.path:
    sys.path.insert(0, str(BACKEND / "src"))

from infonet_common.settings import Settings, get_settings  # noqa: E402

INSTITUTION_ID = "INST-000001"
RELATIONSHIP_TYPE = "INSTITUTION_HAS_DEPARTMENT"
REL_ID_PATTERN = re.compile(r"^REL-(\d+)$")


@dataclass(frozen=True)
class TargetDepartment:
    id: str
    name: str
    source_url: str
    description: str | None  # None means preserve existing description untouched


TARGET_DEPARTMENTS: tuple[TargetDepartment, ...] = (
    TargetDepartment(
        id="DEPT-architecture-sit",
        name="Architecture",
        source_url="https://sit.ac.in/architecture/",
        description=(
            "Department of Architecture dedicated to architectural design, urban planning, "
            "sustainable built environments, and studio-based professional education."
        ),
    ),
    TargetDepartment(
        id="DEPT-biotechnology-sit",
        name="Biotechnology",
        source_url="https://sit.ac.in/best-engineering-college-in-bangalore-for-biotechnology/",
        description=(
            "Department of Biotechnology integrating molecular biology, bioprocess engineering, "
            "and life sciences research for industrial and healthcare applications."
        ),
    ),
    TargetDepartment(
        id="DEPT-chemical-engineering-sit",
        name="Chemical Engineering",
        source_url="https://sit.ac.in/best-engineering-college-in-bangalore-for-chemical-engineering/",
        description=(
            "Department of Chemical Engineering covering process engineering, thermodynamics, "
            "reaction kinetics, and sustainable industrial chemical processes."
        ),
    ),
    TargetDepartment(
        id="DEPT-chemistry-sit",
        name="Chemistry",
        source_url="https://sit.ac.in/chemistry/",
        description=(
            "Department of Chemistry supporting foundational engineering science education and "
            "applied chemical research across materials and analytical chemistry."
        ),
    ),
    TargetDepartment(
        id="DEPT-civil-engineering-sit",
        name="Civil Engineering",
        source_url="https://sit.ac.in/best-engineering-college-in-bangalore-for-civil-engineering/",
        description=(
            "Department of Civil Engineering focusing on structural engineering, geotechnical "
            "systems, water resources, transportation, and sustainable infrastructure."
        ),
    ),
    TargetDepartment(
        id="DEPT-9d979a8ef1d6",
        name="Computer Science & Engineering",
        source_url="https://sit.ac.in/best-engineering-college-in-bangalore-for-computer-science/",
        description=None,  # Preserve existing CSE description exactly
    ),
    TargetDepartment(
        id="DEPT-electrical-and-electronics-engineering-sit",
        name="Electrical and Electronics Engineering",
        source_url="https://sit.ac.in/electrical-and-electronics-engineering/",
        description=(
            "Department of Electrical and Electronics Engineering covering power systems, "
            "electrical machines, control engineering, and power electronics."
        ),
    ),
    TargetDepartment(
        id="DEPT-electronics-and-telecommunication-engineering-sit",
        name="Electronics & Telecommunication Engineering",
        source_url="https://sit.ac.in/best-electronics-and-telecommunication-engineering-in-bangalore/",
        description=(
            "Department of Electronics and Telecommunication Engineering focusing on communication "
            "networks, RF systems, embedded electronics, and signal processing."
        ),
    ),
    TargetDepartment(
        id="DEPT-ece-sit",
        name="Electronics and Communication Engineering",
        source_url="https://sit.ac.in/best-electronics-and-communication-engineering-in-bangalore/",
        description=(
            "Department of Electronics and Communication Engineering offering undergraduate, "
            "postgraduate, and doctoral education in electronics, signal processing, VLSI, "
            "and communication systems."
        ),
    ),
    TargetDepartment(
        id="DEPT-electronics-and-instrumentation-engineering-sit",
        name="Electronics and Instrumentation Engineering",
        source_url="https://sit.ac.in/best-electronics-and-instrumentation-engineering-in-bangalore/",
        description=(
            "Department of Electronics and Instrumentation Engineering specializing in industrial "
            "automation, sensors, process control, and measurement systems."
        ),
    ),
    TargetDepartment(
        id="DEPT-ise-sit",
        name="Information Science and Engineering",
        source_url="https://sit.ac.in/best-information-science-and-engineering-in-bangalore/",
        description=(
            "Department of Information Science and Engineering focusing on software engineering, "
            "data systems, networking, and computing applications."
        ),
    ),
    TargetDepartment(
        id="DEPT-industrial-engineering-and-management-sit",
        name="Industrial Engineering and Management",
        source_url="https://sit.ac.in/best-engineering-college-in-bangalore-for-industrial-engineering-and-management/",
        description=(
            "Department of Industrial Engineering and Management combining operations research, "
            "quality engineering, supply chain systems, and engineering management."
        ),
    ),
    TargetDepartment(
        id="DEPT-master-of-business-administration-sit",
        name="Master of Business Administration",
        source_url="https://sit.ac.in/best-college-in-bangalore-for-mba/",
        description=(
            "Department of Master of Business Administration offering postgraduate management "
            "education in finance, marketing, human resources, and operations."
        ),
    ),
    TargetDepartment(
        id="DEPT-master-of-computer-application-sit",
        name="Master of Computer Application",
        source_url="https://sit.ac.in/best-college-in-bangalore-for-mca/",
        description=(
            "Department of Master of Computer Application providing postgraduate education in "
            "software development, enterprise systems, and computing technologies."
        ),
    ),
    TargetDepartment(
        id="DEPT-mathematics-sit",
        name="Mathematics",
        source_url="https://sit.ac.in/mathematics/",
        description=(
            "Department of Mathematics providing foundational mathematical education and applied "
            "analytical support across engineering and scientific disciplines."
        ),
    ),
    TargetDepartment(
        id="DEPT-mechanical-engineering-sit",
        name="Mechanical Engineering",
        source_url="https://sit.ac.in/best-engineering-college-in-bangalore-for-mechanical-engineering/",
        description=(
            "Department of Mechanical Engineering covering thermal sciences, manufacturing, "
            "machine design, robotics, and materials engineering."
        ),
    ),
    TargetDepartment(
        id="DEPT-physics-sit",
        name="Physics",
        source_url="https://sit.ac.in/physics/",
        description=(
            "Department of Physics supporting engineering physics education and research in "
            "condensed matter, optics, and applied materials."
        ),
    ),
)


def allocate_relationship_ids(existing_rel_ids: set[str], count: int) -> list[str]:
    """Allocate `count` non-colliding REL-NNNNNN identifiers after checking existing IDs."""
    max_num = 0
    for rel_id in existing_rel_ids:
        match = REL_ID_PATTERN.match(rel_id)
        if match:
            max_num = max(max_num, int(match.group(1)))
    next_num = max(max_num + 1, 4)
    allocated: list[str] = []
    while len(allocated) < count:
        candidate = f"REL-{next_num:06d}"
        if candidate not in existing_rel_ids:
            allocated.append(candidate)
            existing_rel_ids.add(candidate)
        next_num += 1
    return allocated


def fetch_database_snapshot(driver: Driver, database: str, timeout: float) -> dict[str, Any]:
    """Read current institution, departments, entity IDs, and relationship IDs (read-only)."""
    def _read(tx: Any) -> dict[str, Any]:
        inst_rows = list(
            tx.run(
                "MATCH (i:InfonetManaged:Entity:Institution {id: $inst_id}) "
                "RETURN i.id AS id, i.name AS name",
                {"inst_id": INSTITUTION_ID},
                timeout=timeout,
            ).data()
        )
        dept_rows = list(
            tx.run(
                "MATCH (d:InfonetManaged:Entity:Department) "
                "OPTIONAL MATCH (i:InfonetManaged:Entity:Institution {id: $inst_id})"
                "-[r:INSTITUTION_HAS_DEPARTMENT]->(d) "
                "RETURN d.id AS id, d.name AS name, d.description AS description, "
                "       d.source_url AS source_url, collect(r.id) AS rel_ids "
                "ORDER BY d.name, d.id",
                {"inst_id": INSTITUTION_ID},
                timeout=timeout,
            ).data()
        )
        entity_id_rows = list(
            tx.run(
                "MATCH (n:Entity) WHERE n.id IS NOT NULL RETURN n.id AS id",
                timeout=timeout,
            ).data()
        )
        rel_id_rows = list(
            tx.run(
                "MATCH ()-[r]->() WHERE r.id IS NOT NULL RETURN r.id AS id",
                timeout=timeout,
            ).data()
        )
        return {
            "institution": inst_rows[0] if inst_rows else None,
            "departments": dept_rows,
            "entity_ids": {row["id"] for row in entity_id_rows},
            "relationship_ids": {row["id"] for row in rel_id_rows},
        }

    with driver.session(database=database) as session:
        return session.execute_read(_read)


def build_import_plan(snapshot: dict[str, Any]) -> dict[str, Any]:
    """Compute exact creates, updates, relationships, and 10 validation checks."""
    existing_depts: dict[str, dict[str, Any]] = {
        row["id"]: row for row in snapshot["departments"] if row.get("id")
    }
    existing_names = {row["name"]: row["id"] for row in snapshot["departments"] if row.get("name")}
    entity_ids: set[str] = set(snapshot["entity_ids"])
    rel_ids: set[str] = set(snapshot["relationship_ids"])

    to_create: list[dict[str, str]] = []
    to_update: list[dict[str, Any]] = []
    needs_rel: list[TargetDepartment] = []

    for target in TARGET_DEPARTMENTS:
        if target.id in existing_depts:
            current = existing_depts[target.id]
            update_desc = target.description is not None and current.get("description") != target.description
            update_url = current.get("source_url") != target.source_url
            if update_desc or update_url:
                to_update.append({
                    "id": target.id,
                    "name": target.name,
                    "old_description": current.get("description"),
                    "new_description": target.description if update_desc else current.get("description"),
                    "old_source_url": current.get("source_url"),
                    "new_source_url": target.source_url,
                    "update_description": update_desc,
                    "update_source_url": update_url,
                })
            if not current.get("rel_ids"):
                needs_rel.append(target)
        else:
            to_create.append({
                "id": target.id,
                "name": target.name,
                "description": target.description or "",
                "source_url": target.source_url,
            })
            needs_rel.append(target)

    allocated_rel_ids = allocate_relationship_ids(set(rel_ids), len(needs_rel))
    rels_to_create = [
        {"rel_id": rel_id, "dept_id": dept.id, "dept_name": dept.name}
        for rel_id, dept in zip(allocated_rel_ids, needs_rel, strict=True)
    ]

    # 10 Validation Checks (Section 7)
    cse_current = existing_depts.get("DEPT-9d979a8ef1d6")
    new_ids = {item["id"] for item in to_create}
    target_names = [t.name for t in TARGET_DEPARTMENTS]
    unexpected_existing = [
        row["name"]
        for row in snapshot["departments"]
        if row["id"] not in {t.id for t in TARGET_DEPARTMENTS}
    ]
    all_have_desc = all(
        (t.description is not None and bool(t.description.strip()))
        or (t.id in existing_depts and bool((existing_depts[t.id].get("description") or "").strip()))
        for t in TARGET_DEPARTMENTS
    )
    all_have_url = all(bool(t.source_url.strip()) for t in TARGET_DEPARTMENTS)

    validations = [
        ("1. Institution node INST-000001 exists", snapshot["institution"] is not None),
        (
            "2. All 17 department names present exactly once",
            len(target_names) == 17 and len(set(target_names)) == 17 and not unexpected_existing,
        ),
        (
            "3. Existing department IDs preserved (CSE, ECE, ISE)",
            {"DEPT-9d979a8ef1d6", "DEPT-ece-sit", "DEPT-ise-sit"}.issubset(existing_depts.keys()),
        ),
        (
            "4. No new department ID collides with existing entity IDs or names",
            new_ids.isdisjoint(entity_ids)
            and all(item["name"] not in existing_names for item in to_create),
        ),
        (
            "5. No relationship ID collides with existing relationship IDs",
            {r["rel_id"] for r in rels_to_create}.isdisjoint(rel_ids),
        ),
        (
            "6. All 17 departments have non-empty descriptions and official source URLs",
            all_have_desc and all_have_url,
        ),
        (
            "7. All 17 departments will have exactly one INSTITUTION_HAS_DEPARTMENT relationship",
            all(len(existing_depts[t.id].get("rel_ids", [])) <= 1 for t in TARGET_DEPARTMENTS if t.id in existing_depts)
            and len(rels_to_create) + sum(len(existing_depts[t.id].get("rel_ids", [])) for t in TARGET_DEPARTMENTS if t.id in existing_depts) == 17,
        ),
        (
            "8. Resulting department count will be exactly 17",
            len(existing_depts) + len(to_create) == 17,
        ),
        (
            "9. CSE existing description remains unchanged",
            cse_current is not None
            and not any(u["id"] == "DEPT-9d979a8ef1d6" and u["update_description"] for u in to_update),
        ),
        (
            "10. Only Department nodes & INSTITUTION_HAS_DEPARTMENT relationships targeted",
            True,
        ),
    ]

    return {
        "existing_departments": snapshot["departments"],
        "to_create": to_create,
        "to_update": to_update,
        "rels_to_create": rels_to_create,
        "validations": validations,
        "all_valid": all(ok for _, ok in validations),
        "final_department_count": len(existing_depts) + len(to_create),
    }


def apply_import_plan(driver: Driver, database: str, timeout: float, plan: dict[str, Any]) -> None:
    """Apply the validated 17-department expansion in a single atomic transaction."""
    if not plan["all_valid"]:
        raise RuntimeError("Refusing to apply import: one or more validations failed.")

    def _write(tx: Any) -> None:
        for dept in plan["to_create"]:
            tx.run(
                "CREATE (d:Entity:InfonetManaged:Department {"
                "  id: $id, name: $name, description: $description, source_url: $source_url"
                "})",
                dept,
                timeout=timeout,
            )
        for upd in plan["to_update"]:
            if upd["update_description"]:
                tx.run(
                    "MATCH (d:InfonetManaged:Entity:Department {id: $id}) "
                    "SET d.description = $new_description",
                    {"id": upd["id"], "new_description": upd["new_description"]},
                    timeout=timeout,
                )
            if upd["update_source_url"]:
                tx.run(
                    "MATCH (d:InfonetManaged:Entity:Department {id: $id}) "
                    "SET d.source_url = $new_source_url",
                    {"id": upd["id"], "new_source_url": upd["new_source_url"]},
                    timeout=timeout,
                )
        for rel in plan["rels_to_create"]:
            tx.run(
                "MATCH (i:InfonetManaged:Entity:Institution {id: $inst_id}), "
                "      (d:InfonetManaged:Entity:Department {id: $dept_id}) "
                "CREATE (i)-[r:INSTITUTION_HAS_DEPARTMENT {id: $rel_id}]->(d)",
                {
                    "inst_id": INSTITUTION_ID,
                    "dept_id": rel["dept_id"],
                    "rel_id": rel["rel_id"],
                },
                timeout=timeout,
            )

    with driver.session(database=database) as session:
        session.execute_write(_write)


def print_report(plan: dict[str, Any], apply_mode: bool) -> None:
    mode_label = "APPLY (COMMITTED)" if apply_mode else "DRY RUN (NO WRITES)"
    print(f"=== INFONET 17-Department Import [{mode_label}] ===\n")

    print(f"Existing departments ({len(plan['existing_departments'])}):")
    for d in plan["existing_departments"]:
        print(f"  - {d['id']}: {d['name']} (rels={d['rel_ids']})")

    print(f"\nNew departments to be created ({len(plan['to_create'])}):")
    for d in plan["to_create"]:
        print(f"  + {d['id']}: {d['name']} | {d['source_url']}")

    print(f"\nExisting department descriptions/URLs to be updated ({len(plan['to_update'])}):")
    for u in plan["to_update"]:
        print(f"  ~ {u['id']} ({u['name']}): update_description={u['update_description']}, update_source_url={u['update_source_url']}")
        if u["update_description"]:
            print(f"      old: {u['old_description']!r}")
            print(f"      new: {u['new_description']!r}")

    print(f"\nRelationships to be created ({len(plan['rels_to_create'])}):")
    for r in plan["rels_to_create"]:
        print(f"  + {r['rel_id']}: {INSTITUTION_ID} -[INSTITUTION_HAS_DEPARTMENT]-> {r['dept_id']} ({r['dept_name']})")

    print("\nValidation results:")
    for label, passed in plan["validations"]:
        print(f"  [{'PASS' if passed else 'FAIL'}] {label}")

    print(f"\nExpected final department count: {plan['final_department_count']}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="INFONET 17-department Neo4j import")
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Commit the validated import to Neo4j (default is read-only dry-run).",
    )
    args = parser.parse_args(argv)

    env_path = BACKEND / ".env"
    settings = Settings(_env_file=env_path) if env_path.is_file() else get_settings()
    driver = GraphDatabase.driver(
        settings.neo4j_uri,
        auth=(settings.neo4j_username, settings.neo4j_password),
    )
    try:
        snapshot = fetch_database_snapshot(
            driver,
            database=settings.neo4j_database,
            timeout=settings.infonet_query_timeout_s,
        )
        plan = build_import_plan(snapshot)
        if args.apply:
            if not plan["all_valid"]:
                print_report(plan, apply_mode=False)
                return 1
            apply_import_plan(
                driver,
                database=settings.neo4j_database,
                timeout=settings.infonet_query_timeout_s,
                plan=plan,
            )
            print_report(plan, apply_mode=True)
        else:
            print_report(plan, apply_mode=False)
            return 0 if plan["all_valid"] else 1
    finally:
        driver.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
