"""Safe, idempotent Neo4j import for INFONET clubs, student organizations, events, and source observations.

Default execution mode is DRY RUN (read-only). Pass --apply to commit changes
inside a single atomic Neo4j write transaction after all validations pass.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

from neo4j import Driver, GraphDatabase

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
DATASET_DIR = ROOT / "normalized_clubs_v1" / "normalized" / "clubs" / "v1"

if str(BACKEND / "src") not in sys.path:
    sys.path.insert(0, str(BACKEND / "src"))

from infonet_common.catalogue import ENTITY_TYPES, RELATIONSHIP_TYPES  # noqa: E402
from infonet_common.settings import Settings, get_settings  # noqa: E402

INSTITUTION_ID = "INST-000001"
REL_ID_PATTERN = re.compile(r"^REL-(\d+)$")


def _neo4j_safe_value(value: Any) -> Any:
    """Convert nested dicts/lists-of-dicts to JSON strings; keep primitives/lists of primitives."""
    if value is None:
        return None
    if isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, list):
        if all(isinstance(item, (str, int, float, bool)) for item in value):
            return value
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, dict):
        return json.dumps(value, ensure_ascii=False)
    return str(value)


def _clean_properties(raw: dict[str, Any]) -> dict[str, Any]:
    """Omit None values and serialize any nested structures for Neo4j compatibility."""
    cleaned: dict[str, Any] = {}
    for key, value in raw.items():
        if value is None:
            continue
        safe = _neo4j_safe_value(value)
        if safe is not None:
            cleaned[key] = safe
    return cleaned


def allocate_relationship_ids(existing_rel_ids: set[str], count: int) -> list[str]:
    """Allocate `count` globally non-colliding REL-NNNNNN IDs."""
    max_num = 0
    for rel_id in existing_rel_ids:
        match = REL_ID_PATTERN.match(rel_id)
        if match:
            max_num = max(max_num, int(match.group(1)))
    next_num = max(max_num + 1, 1)
    allocated: list[str] = []
    seen = set(existing_rel_ids)
    while len(allocated) < count:
        candidate = f"REL-{next_num:06d}"
        if candidate not in seen:
            allocated.append(candidate)
            seen.add(candidate)
        next_num += 1
    return allocated


def load_dataset(dataset_dir: Path = DATASET_DIR) -> dict[str, Any]:
    """Load organizations, events, relationships, and source observations from normalized JSON."""
    orgs_doc = json.loads((dataset_dir / "organizations.json").read_text(encoding="utf-8"))
    events_doc = json.loads((dataset_dir / "events.json").read_text(encoding="utf-8"))
    rels_doc = json.loads((dataset_dir / "relationships.json").read_text(encoding="utf-8"))
    obs_doc = json.loads((dataset_dir / "source_observations.json").read_text(encoding="utf-8"))

    obs_records = obs_doc["records"]
    obs_urls = {
        rec["id"]: rec["properties"].get("url")
        for rec in obs_records
        if rec.get("id") and rec.get("properties", {}).get("url")
    }

    organizations: list[dict[str, Any]] = []
    for rec in orgs_doc["records"]:
        raw_props = dict(rec["properties"])
        kind = raw_props.get("organization_kind")
        if kind == "student_organization":
            primary_label = "StudentOrganization"
        elif kind in ("club", "professional_student_chapter"):
            primary_label = "Club"
        else:
            primary_label = "Unknown"

        if "source_url" not in raw_props or not raw_props.get("source_url"):
            for sid in raw_props.get("source_ids", []):
                if sid in obs_urls:
                    raw_props["source_url"] = obs_urls[sid]
                    break

        organizations.append({
            "id": rec["id"],
            "primary_label": primary_label,
            "labels": ["Entity", "InfonetManaged", primary_label],
            "properties": _clean_properties(raw_props),
        })

    events: list[dict[str, Any]] = []
    for rec in events_doc["records"]:
        raw_props = dict(rec["properties"])
        if "source_url" not in raw_props or not raw_props.get("source_url"):
            for sid in raw_props.get("source_ids", []):
                if sid in obs_urls:
                    raw_props["source_url"] = obs_urls[sid]
                    break
        events.append({
            "id": rec["id"],
            "labels": ["Entity", "InfonetManaged", "Event"],
            "properties": _clean_properties(raw_props),
        })

    observations: list[dict[str, Any]] = []
    for rec in obs_records:
        observations.append({
            "id": rec["id"],
            "labels": ["SourceObservation", "InfonetManaged"],
            "properties": _clean_properties(dict(rec["properties"])),
        })

    event_rels: list[dict[str, Any]] = []
    skipped_rels: list[dict[str, Any]] = []
    for rel in rels_doc["relationships"]:
        if rel.get("type") == "ORGANIZES_EVENT" and not rel.get("import_blockers"):
            rel_props = dict(rel.get("properties") or {})
            obs_ids = rel_props.get("source_observation_ids") or []
            source_url = obs_urls.get(obs_ids[0]) if obs_ids else None
            if source_url and "source_url" not in rel_props:
                rel_props["source_url"] = source_url
            event_rels.append({
                "source_rel_id": rel["id"],
                "from_id": rel["from"]["id"],
                "to_id": rel["to"]["id"],
                "type": "CLUB_ORGANIZES_EVENT",
                "properties": _clean_properties({
                    k: v for k, v in rel_props.items() if k != "id"
                }),
            })
        else:
            skipped_rels.append({
                "id": rel.get("id"),
                "type": rel.get("type"),
                "blockers": rel.get("import_blockers", []),
            })

    return {
        "organizations": organizations,
        "events": events,
        "observations": observations,
        "event_rels": event_rels,
        "skipped_rels": skipped_rels,
        "obs_urls": obs_urls,
    }


def fetch_database_snapshot(driver: Driver, database: str, timeout: float) -> dict[str, Any]:
    """Read existing institution, entities, source observations, and relationships (read-only)."""
    def _read(tx: Any) -> dict[str, Any]:
        inst_rows = list(
            tx.run(
                "MATCH (i:InfonetManaged:Entity:Institution {id: $inst_id}) "
                "RETURN i.id AS id, i.name AS name",
                {"inst_id": INSTITUTION_ID},
                timeout=timeout,
            ).data()
        )
        entity_rows = list(
            tx.run(
                "MATCH (n:Entity) WHERE n.id IS NOT NULL "
                "RETURN n.id AS id, n.name AS name, labels(n) AS labels",
                timeout=timeout,
            ).data()
        )
        obs_rows = list(
            tx.run(
                "MATCH (s:SourceObservation) WHERE s.id IS NOT NULL "
                "RETURN s.id AS id, s.title AS title, labels(s) AS labels",
                timeout=timeout,
            ).data()
        )
        rel_rows = list(
            tx.run(
                "MATCH (a)-[r]->(b) "
                "RETURN r.id AS rel_id, type(r) AS rel_type, a.id AS from_id, b.id AS to_id",
                timeout=timeout,
            ).data()
        )
        return {
            "institution": inst_rows[0] if inst_rows else None,
            "entities": {row["id"]: row for row in entity_rows},
            "observations": {row["id"]: row for row in obs_rows},
            "existing_rel_ids": {row["rel_id"] for row in rel_rows if row.get("rel_id")},
            "existing_edges": {
                (row["from_id"], row["rel_type"], row["to_id"])
                for row in rel_rows
                if row.get("from_id") and row.get("to_id")
            },
        }

    with driver.session(database=database) as session:
        return session.execute_read(_read)


def build_import_plan(dataset: dict[str, Any], snapshot: dict[str, Any]) -> dict[str, Any]:
    """Build deterministic import plan and run all validation checks."""
    existing_entities: dict[str, dict[str, Any]] = snapshot["entities"]
    existing_obs: dict[str, dict[str, Any]] = snapshot["observations"]
    existing_rel_ids: set[str] = set(snapshot["existing_rel_ids"])
    existing_edges: set[tuple[str, str, str]] = set(snapshot["existing_edges"])

    orgs_to_create: list[dict[str, Any]] = []
    events_to_create: list[dict[str, Any]] = []
    obs_to_create: list[dict[str, Any]] = []
    conflicts: list[str] = []

    for org in dataset["organizations"]:
        oid = org["id"]
        if oid in existing_entities:
            cur = existing_entities[oid]
            if cur.get("name") != org["properties"].get("name") or org["primary_label"] not in cur.get("labels", []):
                conflicts.append(f"Organization ID collision/conflict: {oid}")
        else:
            orgs_to_create.append(org)

    for evt in dataset["events"]:
        eid = evt["id"]
        if eid in existing_entities:
            cur = existing_entities[eid]
            if cur.get("name") != evt["properties"].get("name") or "Event" not in cur.get("labels", []):
                conflicts.append(f"Event ID collision/conflict: {eid}")
        else:
            events_to_create.append(evt)

    for obs in dataset["observations"]:
        sid = obs["id"]
        if sid in existing_obs:
            cur = existing_obs[sid]
            if cur.get("title") != obs["properties"].get("title"):
                conflicts.append(f"SourceObservation ID collision/conflict: {sid}")
        else:
            obs_to_create.append(obs)

    # Candidate relationships
    pending_rels: list[dict[str, Any]] = []
    for org in dataset["organizations"]:
        rel_type = (
            "INSTITUTION_HAS_STUDENT_ORGANIZATION"
            if org["primary_label"] == "StudentOrganization"
            else "INSTITUTION_HAS_CLUB"
        )
        edge_key = (INSTITUTION_ID, rel_type, org["id"])
        if edge_key not in existing_edges:
            pending_rels.append({
                "from_id": INSTITUTION_ID,
                "to_id": org["id"],
                "type": rel_type,
                "properties": _clean_properties({
                    "verification_status": org["properties"].get("verification_status"),
                    "source_url": org["properties"].get("source_url"),
                    "source_observation_ids": org["properties"].get("source_ids"),
                }),
            })

    for er in dataset["event_rels"]:
        edge_key = (er["from_id"], er["type"], er["to_id"])
        if edge_key not in existing_edges:
            pending_rels.append(er)

    allocated_rel_ids = allocate_relationship_ids(existing_rel_ids, len(pending_rels))
    rels_to_create = [
        {**rel, "rel_id": rel_id}
        for rel, rel_id in zip(pending_rels, allocated_rel_ids, strict=True)
    ]

    club_count = sum(1 for o in dataset["organizations"] if o["primary_label"] == "Club")
    student_org_count = sum(1 for o in dataset["organizations"] if o["primary_label"] == "StudentOrganization")
    all_unknown_status = all(
        o["properties"].get("operational_status") == "unknown"
        for o in dataset["organizations"]
    )
    all_orgs_valid = len(dataset["organizations"]) == 40 and all(
        bool(o.get("id")) and bool(o["properties"].get("name"))
        for o in dataset["organizations"]
    )
    all_events_valid = len(dataset["events"]) == 10 and all(
        bool(e.get("id")) and bool(e["properties"].get("name"))
        for e in dataset["events"]
    )
    all_obs_valid = len(dataset["observations"]) == 6 and all(
        bool(s.get("id")) and bool(s["properties"].get("url"))
        for s in dataset["observations"]
    )
    allowed_rel_types = {r["type"] for r in rels_to_create}.issubset(RELATIONSHIP_TYPES)
    allowed_labels = {"Club", "StudentOrganization", "Event"}.issubset(ENTITY_TYPES)

    validations = [
        ("1. Institution INST-000001 exists", snapshot["institution"] is not None),
        ("2. All 40 organization records have valid IDs and names", all_orgs_valid),
        ("3. All 10 event records have valid IDs and names", all_events_valid),
        ("4. No entity IDs collide with conflicting existing entities", len(conflicts) == 0),
        ("5. All 6 source observation IDs are valid and non-conflicting", all_obs_valid),
        (
            "6. Classification matches approved plan (38 Club, 2 StudentOrganization, operational_status=unknown)",
            club_count == 38 and student_org_count == 2 and all_unknown_status and allowed_labels,
        ),
        (
            "7. Relationship mapping valid (no blocked/coordinator/Medini edges; types in catalogue)",
            len(dataset["event_rels"]) == 9 and allowed_rel_types,
        ),
        (
            "8. All allocated relationship IDs are globally unique and non-colliding",
            {r["rel_id"] for r in rels_to_create}.isdisjoint(existing_rel_ids),
        ),
    ]

    return {
        "orgs_to_create": orgs_to_create,
        "events_to_create": events_to_create,
        "obs_to_create": obs_to_create,
        "rels_to_create": rels_to_create,
        "skipped_rels": dataset["skipped_rels"],
        "conflicts": conflicts,
        "validations": validations,
        "all_valid": all(ok for _, ok in validations),
        "totals": {
            "clubs": club_count,
            "student_organizations": student_org_count,
            "events": len(dataset["events"]),
            "source_observations": len(dataset["observations"]),
            "relationships_new": len(rels_to_create),
        },
    }


def apply_import_plan(driver: Driver, database: str, timeout: float, plan: dict[str, Any]) -> None:
    """Commit the validated clubs, events, observations, and relationships atomically."""
    if not plan["all_valid"]:
        raise RuntimeError("Refusing to apply import: one or more validations failed.")

    def _write(tx: Any) -> None:
        for org in plan["orgs_to_create"]:
            label = org["primary_label"]
            tx.run(
                f"CREATE (n:Entity:InfonetManaged:{label}) SET n = $props",
                {"props": org["properties"]},
                timeout=timeout,
            )
        for evt in plan["events_to_create"]:
            tx.run(
                "CREATE (n:Entity:InfonetManaged:Event) SET n = $props",
                {"props": evt["properties"]},
                timeout=timeout,
            )
        for obs in plan["obs_to_create"]:
            tx.run(
                "CREATE (n:SourceObservation:InfonetManaged) SET n = $props",
                {"props": obs["properties"]},
                timeout=timeout,
            )
        for rel in plan["rels_to_create"]:
            rtype = rel["type"]
            if rtype not in RELATIONSHIP_TYPES:
                raise RuntimeError(f"Disallowed relationship type: {rtype}")
            props = {**rel["properties"], "id": rel["rel_id"]}
            tx.run(
                f"MATCH (a:InfonetManaged:Entity {{id: $from_id}}), "
                f"      (b:InfonetManaged:Entity {{id: $to_id}}) "
                f"CREATE (a)-[r:{rtype}]->(b) SET r = $props",
                {"from_id": rel["from_id"], "to_id": rel["to_id"], "props": props},
                timeout=timeout,
            )

    with driver.session(database=database) as session:
        session.execute_write(_write)


def print_report(plan: dict[str, Any], apply_mode: bool) -> None:
    mode = "APPLY (COMMITTED)" if apply_mode else "DRY RUN (NO WRITES)"
    print(f"=== INFONET Clubs & Events Import [{mode}] ===\n")
    t = plan["totals"]
    print(
        f"Dataset totals: {t['clubs']} Club, {t['student_organizations']} StudentOrganization, "
        f"{t['events']} Event, {t['source_observations']} SourceObservation"
    )
    print(
        f"Planned creates: {len(plan['orgs_to_create'])} organizations, "
        f"{len(plan['events_to_create'])} events, "
        f"{len(plan['obs_to_create'])} source observations, "
        f"{len(plan['rels_to_create'])} relationships"
    )

    if plan["skipped_rels"]:
        print(f"\nExcluded relationships ({len(plan['skipped_rels'])}):")
        for s in plan["skipped_rels"]:
            print(f"  x {s['id']} ({s['type']}): blockers={s['blockers']}")

    if plan["conflicts"]:
        print("\nCONFLICTS DETECTED:")
        for c in plan["conflicts"]:
            print(f"  ! {c}")

    print("\nRelationship ID range to create:")
    if plan["rels_to_create"]:
        print(
            f"  {plan['rels_to_create'][0]['rel_id']} .. {plan['rels_to_create'][-1]['rel_id']} "
            f"({len(plan['rels_to_create'])} total)"
        )
    else:
        print("  (none)")

    print("\nValidation results:")
    for label, passed in plan["validations"]:
        print(f"  [{'PASS' if passed else 'FAIL'}] {label}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="INFONET clubs, organizations, and events import")
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Commit validated records to Neo4j inside a single transaction (default is dry-run).",
    )
    args = parser.parse_args(argv)

    dataset = load_dataset()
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
        plan = build_import_plan(dataset, snapshot)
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
