ï»¿"""Explicitly controlled first institution migration for INFONET.

Default mode and --preflight are read-only. Only --apply performs writes.
The script deliberately does not touch Stage-1 files or the HOD override.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND / "src"))

from infonet_common.settings import get_settings  # noqa: E402
from infonet_common.catalogue import ENTITY_TYPES as CANONICAL_ENTITY_TYPES, RELATIONSHIP_DIRECTIONS

_CROSSWALK = json.loads((BACKEND / "config/migration_crosswalk.json").read_text(encoding="utf-8"))["first_institution_migration"]
INSTITUTION_ID = _CROSSWALK["institution_id"]
INSTITUTION_REL_ID = _CROSSWALK["institution_department_relationship_id"]
DEPARTMENT_ID = _CROSSWALK["department_id"]
DEPARTMENT_RELATIONSHIP_IDS = _CROSSWALK["department_relationship_ids"]
SUPPORTED_DEPARTMENTS = ("CSE", "ECE", "ISE")
DEFAULT_DATASETS_ROOT = ROOT / _CROSSWALK["normalized_dataset_root"]
AFFILIATION_RELATIONSHIP = "AFFILIATED_WITH"
ACCEPTED_HOSTS = frozenset(
    value.lower().rstrip(".")
    for value in json.loads((BACKEND / "config/official_sources.json").read_text(encoding="utf-8"))["accepted_official_hostnames"]
)
OBSERVATION_SOURCES = {
    "ProgramConflict": ROOT / "sit-kg-pipeline/sit-kg-pipeline/out/02_normalized/source_observations/program_conflicts.jsonl",
    "HodClaim": ROOT / "sit-kg-pipeline/sit-kg-pipeline/out/02_normalized/source_observations/hod_claims.jsonl",
}
ENTITY_PROVENANCE_FIELDS = (
    "source_url", "source_evidence", "source_section", "content_hash",
    "extraction_method", "extraction_status",
)
RELATIONSHIP_PROVENANCE_FIELDS = ("source_url", "confidence_status")
PRESERVED_HOD_OVERRIDE = BACKEND / "config/relationship_overrides.json"
MANIFEST_PATH = BACKEND / "migration_state/first_institution_manifest.json"
CONSTRAINT_NAME = "infonet_source_observation_id"
TRANSACTION_PLAN = {
    "schema": "implicit_session_transaction",
    "data_apply": "managed_write_transaction",
    "data_rollback": "managed_write_transaction",
    "schema_rollback": "implicit_session_transaction",
}


def _hod_override() -> dict[str, Any]:
    records = json.loads(PRESERVED_HOD_OVERRIDE.read_text(encoding="utf-8"))
    matches = [
        item for item in records
        if item.get("type") == "IS_HOD_OF" and item.get("target_id") == DEPARTMENT_ID
    ]
    if len(matches) != 1:
        raise MigrationError("Expected exactly one configured CSE HOD override")
    override = matches[0]
    if (override.get("status"), override.get("confirmation_source"), override.get("independent_source_verified")) != (
        "current", "user_confirmed", False
    ):
        raise MigrationError("Configured CSE HOD override is not in the approved user-confirmed state")
    return override


class MigrationError(RuntimeError):
    """Raised when preflight or migration validation fails closed."""


def official_source_url(url: str) -> bool:
    """Accept HTTPS URLs on the exact allow-listed hostname only."""
    try:
        parsed = urlsplit(url)
        hostname = (parsed.hostname or "").lower().rstrip(".")
        return parsed.scheme.lower() == "https" and hostname in ACCEPTED_HOSTS and parsed.username is None and parsed.password is None
    except ValueError:
        return False


def _json_line_records(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError as exc:
            raise MigrationError(f"Invalid JSON in {path}:{line_number}: {exc}") from exc
        if not isinstance(value, dict) or not isinstance(value.get("id"), str) or not value["id"]:
            raise MigrationError(f"Observation in {path}:{line_number} needs a string id")
        records.append(value)
    ids = [record["id"] for record in records]
    if len(ids) != len(set(ids)):
        raise MigrationError(f"Duplicate observation IDs in {path}")
    return records


def load_observations() -> dict[str, list[dict[str, Any]]]:
    loaded = {kind: _json_line_records(path) for kind, path in OBSERVATION_SOURCES.items()}
    if any(not loaded[kind] for kind in loaded):
        raise MigrationError("Both source-observation files must contain records")
    return loaded


def _neo4j_props(record: dict[str, Any], excluded: set[str]) -> dict[str, Any]:
    """Flatten Neo4j-compatible values while retaining the full normalized row."""
    props: dict[str, Any] = {}
    for key, value in record.items():
        if key in excluded or value is None:
            continue
        if isinstance(value, (str, int, float, bool)):
            props[key] = value
        elif isinstance(value, list) and all(item is None or isinstance(item, (str, int, float, bool)) for item in value):
            props[key] = [item for item in value if item is not None]
        elif isinstance(value, (dict, list)):
            props[f"{key}_json"] = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    props["normalized_payload_json"] = json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return props


def _entity_props(record: dict[str, Any]) -> dict[str, Any]:
    return _neo4j_props(record, {"type", "entity_type"})


def _relationship_props(record: dict[str, Any]) -> dict[str, Any]:
    return _neo4j_props(record, {"type", "relationship_type", "source_id", "target_id"})


def _counts_by_type(records: list[dict[str, Any]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for record in records:
        entity_type = record.get("type") or record.get("entity_type")
        counts[entity_type] = counts.get(entity_type, 0) + 1
    return counts


def _counts_by_relationship(records: list[dict[str, Any]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for record in records:
        relationship_type = record.get("relationship_type") or record.get("type")
        counts[relationship_type] = counts.get(relationship_type, 0) + 1
    return counts


def _normalized_sources(root: Path) -> tuple[list[tuple[str, str, str, str]], dict[str, str]]:
    """Return shared entity/relationship JSONL text without extracting archives."""
    root = root.expanduser()
    if root.is_file() and zipfile.is_zipfile(root):
        with zipfile.ZipFile(root) as archive:
            sources: list[tuple[str, str, str, str]] = []
            hashes: dict[str, str] = {}
            for group in ("entities", "relationships"):
                suffix = f"/out/02_normalized/{group}/"
                members = sorted(name for name in archive.namelist() if suffix in f"/{name}" and name.endswith(".jsonl"))
                if not members:
                    raise MigrationError(f"Archive does not contain out/02_normalized/{group}/*.jsonl")
                for member in members:
                    payload = archive.read(member)
                    logical_name = f"{group}/{Path(member).name}"
                    sources.append((group, logical_name, payload.decode("utf-8-sig"), member))
                    hashes[f"normalized_{logical_name.replace('/', '_')}"] = hashlib.sha256(payload).hexdigest()
            return sources, {**hashes, "_archive_path": str(root.resolve())}

    candidates = [root, root / "out" / "02_normalized", root / "sit-kg-pipeline" / "out" / "02_normalized"]
    base = next((candidate for candidate in candidates if (candidate / "entities").is_dir() and (candidate / "relationships").is_dir()), None)
    if base is None:
        return [], {"_directory_path": str(root.resolve()), "_missing": "shared_entities_and_relationships"}
    sources = []
    hashes = {}
    for group in ("entities", "relationships"):
        paths = sorted((base / group).glob("*.jsonl"))
        if not paths:
            raise MigrationError(f"No JSONL files found under {base / group}")
        for path in paths:
            payload = path.read_bytes()
            logical_name = f"{group}/{path.name}"
            sources.append((group, logical_name, payload.decode("utf-8-sig"), str(path.resolve())))
            hashes[f"normalized_{logical_name.replace('/', '_')}"] = hashlib.sha256(payload).hexdigest()
    hashes["_directory_path"] = str(base.resolve())
    return sources, hashes


def _parse_jsonl_text(text: str, description: str) -> list[dict[str, Any]]:
    records = []
    for line_number, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError as exc:
            raise MigrationError(f"Invalid JSON in {description}:{line_number}: {exc}") from exc
        if not isinstance(record, dict) or not isinstance(record.get("id"), str) or not record["id"]:
            raise MigrationError(f"Normalized record in {description}:{line_number} needs a string id")
        records.append(record)
    return records


def load_department_datasets(root: Path = DEFAULT_DATASETS_ROOT) -> dict[str, dict[str, Any]]:
    """Read shared Stage-1 JSONL files, partitioned by explicit department identity."""
    entity_file_types = {
        "departments.jsonl": "Department", "people.jsonl": "Person",
        "laboratories.jsonl": "Laboratory", "facilities.jsonl": "Facility",
        "programs.jsonl": "Program", "specializations.jsonl": "Specialization",
    }
    source_relationship_endpoints = {
        "AFFILIATED_WITH": ("person_id", "department_id"),
        "HAS_LABORATORY": ("department_id", "laboratory_id"),
        "HAS_FACILITY": ("department_id", "facility_id"),
        "OFFERS_SPECIALIZATION": ("department_id", "specialization_id"),
        "OFFERS_PROGRAM": ("department_id", "program_id"),
        "SPECIALIZES_IN": ("person_id", "specialization_id"),
    }
    sources, source_hashes = _normalized_sources(root)
    raw_entities: list[tuple[str, dict[str, Any]]] = []
    raw_relationships: list[tuple[str, dict[str, Any]]] = []
    input_files: list[dict[str, str]] = []
    for group, logical_name, text, source_location in sources:
        input_files.append({"name": logical_name, "source": source_location, "sha256": source_hashes[f"normalized_{logical_name.replace('/', '_')}"]})
        rows = _parse_jsonl_text(text, logical_name)
        destination = raw_entities if group == "entities" else raw_relationships
        destination.extend((logical_name, row) for row in rows)

    all_entity_ids: dict[str, tuple[str, dict[str, Any]]] = {}
    entity_types: dict[str, str] = {}
    entity_department_codes: dict[str, str] = {}
    department_ids: dict[str, str] = {}
    normalized_entities: dict[str, list[dict[str, Any]]] = {code: [] for code in SUPPORTED_DEPARTMENTS}
    for file_name, raw in raw_entities:
        canonical_type = entity_file_types.get(Path(file_name).name)
        raw_type = raw.get("type") or raw.get("entity_type")
        if raw_type:
            normalized_type = {
                "department": "Department", "person": "Person", "laboratory": "Laboratory",
                "facility": "Facility", "program": "Program", "specialization": "Specialization",
            }.get(str(raw_type).casefold(), raw_type)
            if canonical_type and normalized_type != canonical_type:
                raise MigrationError(f"Entity {raw['id']} type {raw_type!r} conflicts with source file {file_name}")
            canonical_type = normalized_type
        if canonical_type not in CANONICAL_ENTITY_TYPES:
            raise MigrationError(f"Entity {raw['id']} has unsupported or unknown normalized type")
        if raw["id"] in all_entity_ids:
            raise MigrationError(f"Duplicate entity ID across shared normalized files: {raw['id']}")
        if not isinstance(raw.get("name"), str) or not raw["name"].strip():
            raise MigrationError(f"Entity {raw['id']} needs a non-empty name")
        code = str(raw.get("department_code") or "").upper()
        dep_id = raw.get("department_id")
        if canonical_type == "Department":
            if not code and raw["id"] == DEPARTMENT_ID:
                code = "CSE"
            if not code:
                raise MigrationError(f"Department {raw['id']} is missing department_code")
            dep_id = raw["id"]
            if code in department_ids:
                raise MigrationError(f"Multiple Department entities declare department_code {code}")
            department_ids[code] = dep_id
        elif not code and dep_id:
            code = next((dept_code for dept_code, known_id in department_ids.items() if known_id == dep_id), "")
        if code not in SUPPORTED_DEPARTMENTS:
            raise MigrationError(f"Entity {raw['id']} has missing or unsupported department_code {code!r}")
        if canonical_type != "Department" and (not dep_id or (code in department_ids and department_ids[code] != dep_id)):
            raise MigrationError(f"Entity {raw['id']} department_id does not match Department {code}")
        record = {**raw, "type": canonical_type}
        all_entity_ids[raw["id"]] = (canonical_type, record)
        entity_types[raw["id"]] = canonical_type
        entity_department_codes[raw["id"]] = code
        normalized_entities[code].append(record)

    for code in SUPPORTED_DEPARTMENTS:
        if code in department_ids and department_ids[code] != DEPARTMENT_ID and code == "CSE":
            raise MigrationError("Shared normalized CSE Department ID differs from the preserved crosswalk ID")
        if normalized_entities[code] and code not in department_ids:
            raise MigrationError(f"Shared normalized {code} records exist without a Department entity")

    normalized_relationships: dict[str, list[dict[str, Any]]] = {code: [] for code in SUPPORTED_DEPARTMENTS}
    all_relationship_ids: set[str] = set()
    for file_name, raw in raw_relationships:
        relationship_id = raw["id"]
        if relationship_id in all_relationship_ids:
            raise MigrationError(f"Duplicate relationship ID across shared normalized files: {relationship_id}")
        if relationship_id in all_entity_ids:
            raise MigrationError(f"Relationship ID collides with a normalized entity ID: {relationship_id}")
        all_relationship_ids.add(relationship_id)
        relationship_type = raw.get("relationship_type") or raw.get("type")
        if relationship_type not in RELATIONSHIP_DIRECTIONS:
            raise MigrationError(f"Relationship {relationship_id} has unsupported type {relationship_type!r}")
        if relationship_type not in source_relationship_endpoints:
            raise MigrationError(f"No normalized endpoint mapping is defined for {relationship_type}")
        source_field, target_field = source_relationship_endpoints[relationship_type]
        source_id = raw.get("source_id") or raw.get(source_field)
        target_id = raw.get("target_id") or raw.get(target_field)
        if source_id not in all_entity_ids or target_id not in all_entity_ids:
            raise MigrationError(f"Relationship {relationship_id} references a missing normalized endpoint ({source_id}, {target_id})")
        actual = (entity_types[source_id], entity_types[target_id])
        if actual != RELATIONSHIP_DIRECTIONS[relationship_type]:
            raise MigrationError(f"Relationship {relationship_id} endpoints {actual!r} do not match {RELATIONSHIP_DIRECTIONS[relationship_type]!r}")
        explicit_department_id = raw.get("department_id")
        if explicit_department_id:
            code = next((dept_code for dept_code, known_id in department_ids.items() if known_id == explicit_department_id), "")
        else:
            source_code = entity_department_codes[source_id]
            target_code = entity_department_codes[target_id]
            if source_code != target_code:
                raise MigrationError(f"Relationship {relationship_id} endpoints belong to different departments without an explicit department_id")
            code = source_code
        if code not in SUPPORTED_DEPARTMENTS:
            raise MigrationError(f"Relationship {relationship_id} has missing or unsupported department_id {explicit_department_id!r}")
        if entity_department_codes[source_id] != code or entity_department_codes[target_id] != code:
            raise MigrationError(f"Relationship {relationship_id} department identity conflicts with its endpoints")
        record = {**raw, "relationship_type": relationship_type, "source_id": source_id, "target_id": target_id}
        normalized_relationships[code].append(record)

    # The shared Stage-1 rows encode specialization ownership on the entity
    # (department_code/department_id), while SPECIALIZES_IN rows only connect
    # people to specializations. Materialize the ownership edge from that
    # explicit source field using the specialization's stable existing ID.
    for code in SUPPORTED_DEPARTMENTS:
        for specialization in (entity for entity in normalized_entities[code] if entity["type"] == "Specialization"):
            if any(
                rel["relationship_type"] == "OFFERS_SPECIALIZATION" and rel["target_id"] == specialization["id"]
                for rel in normalized_relationships[code]
            ):
                continue
            relation_id = f"REL-DEPT-SPECIALIZATION-{specialization['id']}"
            if relation_id in all_relationship_ids or relation_id in all_entity_ids:
                raise MigrationError(f"Derived specialization ownership ID collides with a normalized record: {relation_id}")
            all_relationship_ids.add(relation_id)
            normalized_relationships[code].append({
                "id": relation_id,
                "relationship_type": "OFFERS_SPECIALIZATION",
                "source_id": department_ids[code],
                "target_id": specialization["id"],
                "department_id": department_ids[code],
                "specialization_id": specialization["id"],
                "derivation_method": "explicit_normalized_department_id",
                "derived_from_entity_id": specialization["id"],
            })

    loaded: dict[str, dict[str, Any]] = {}
    for code in SUPPORTED_DEPARTMENTS:
        if code not in department_ids:
            loaded[code] = {
                "status": "missing_data", "directory": str(root), "entities": [], "relationships": [],
                "department_id": None, "provenance_gaps": [], "derived_relationships": [], "name_collision_candidates": [],
                "input_files": input_files,
            }
            continue
        entities = normalized_entities[code]
        relationships = normalized_relationships[code]
        provenance_gaps = []
        derived_relationships = [record for record in relationships if record.get("derivation_method")]
        for record in entities:
            missing = [field for field in ENTITY_PROVENANCE_FIELDS if not record.get(field)]
            if missing:
                provenance_gaps.append({"record_type": "entity", "id": record["id"], "missing_fields": missing})
        for record in relationships:
            if record.get("derivation_method"):
                if not record.get("derived_from_entity_id") or not record.get("department_id"):
                    raise MigrationError(f"Derived relationship {record['id']} is missing explicit derivation provenance")
                continue
            missing = [field for field in RELATIONSHIP_PROVENANCE_FIELDS if not record.get(field)]
            if missing:
                provenance_gaps.append({"record_type": "relationship", "id": record["id"], "missing_fields": missing})
        loaded[code] = {
            "status": "ready", "directory": str(root), "entities": entities,
            "relationships": relationships, "department_id": department_ids[code],
            "provenance_gaps": provenance_gaps, "derived_relationships": derived_relationships,
            "entity_types": {row["id"]: row["type"] for row in entities},
            "input_files": input_files,
        }

    names: dict[tuple[str, str], list[str]] = {}
    for code in SUPPORTED_DEPARTMENTS:
        for entity in loaded[code]["entities"]:
            key = (entity["type"], " ".join(entity["name"].casefold().split()))
            names.setdefault(key, []).append(entity["id"])
    duplicates = [
        {"entity_type": key[0], "normalized_name": key[1], "entity_ids": sorted(ids), "resolution": "preserve_separately_no_name_only_merge"}
        for key, ids in names.items() if len(ids) > 1
    ]
    for code in loaded:
        loaded[code]["name_collision_candidates"] = duplicates
    loaded["_source"] = {"hashes": source_hashes, "root": str(root.resolve())}
    return loaded


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _input_sha256(record: dict[str, Any]) -> str:
    path = Path(record["path"])
    if not path.is_absolute():
        path = ROOT / path
    if record.get("member"):
        with zipfile.ZipFile(path) as archive:
            payload = archive.read(record["member"])
    else:
        payload = path.read_bytes()
    return hashlib.sha256(payload).hexdigest()


def _run(tx: Any, query: str, **parameters: Any) -> list[dict[str, Any]]:
    return list(tx.run(query, parameters).data())


def _constraint_state(tx: Any) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    constraints = _run(
        tx,
        "SHOW CONSTRAINTS YIELD name, type, entityType, labelsOrTypes, properties "
        "RETURN name, type, entityType, labelsOrTypes, properties",
    )
    indexes = _run(
        tx,
        "SHOW INDEXES YIELD name, type, entityType, labelsOrTypes, properties, state "
        "RETURN name, type, entityType, labelsOrTypes, properties, state",
    )
    return constraints, indexes


def _state_query(
    tx: Any,
    observation_ids: list[str],
    candidate_entity_ids: list[str] | None = None,
    candidate_relationship_ids: list[str] | None = None,
    candidate_department_ids: list[str] | None = None,
) -> dict[str, Any]:
    candidate_entity_ids = candidate_entity_ids or []
    candidate_relationship_ids = candidate_relationship_ids or []
    candidate_department_ids = candidate_department_ids or []
    department_rows = _run(
        tx,
        "MATCH (d:InfonetManaged:Entity:Department {id: $id}) RETURN properties(d) AS props, labels(d) AS labels",
        id=DEPARTMENT_ID,
    )
    affiliation_rows = _run(
        tx,
        "MATCH (a:InfonetManaged:Entity)-[r:AFFILIATED_WITH]->(d:InfonetManaged:Entity:Department {id: $id}) "
        "RETURN a.id AS source_id, d.id AS target_id, properties(r) AS props",
        id=DEPARTMENT_ID,
    )
    cse_graph_rows = _run(
        tx,
        "MATCH (d:InfonetManaged:Entity:Department {id: $id}) "
        "OPTIONAL MATCH (a:InfonetManaged:Entity)-[r]->(b:InfonetManaged:Entity) "
        "WHERE a.id = d.id OR b.id = d.id "
        "WITH collect(DISTINCT r) AS rels, collect(DISTINCT a.id) + collect(DISTINCT b.id) AS endpoint_ids "
        "RETURN size([r IN rels WHERE r IS NOT NULL]) AS relationships, "
        "size(reduce(ids = [], id IN endpoint_ids | CASE WHEN id IS NULL OR id IN ids THEN ids ELSE ids + id END)) AS entities",
        id=DEPARTMENT_ID,
    )
    institution_rows = _run(
        tx,
        "MATCH (i:InfonetManaged:Entity:Institution {id: $id}) RETURN properties(i) AS props, labels(i) AS labels",
        id=INSTITUTION_ID,
    )
    edge_rows = _run(
        tx,
        "MATCH (i:InfonetManaged:Entity:Institution)-[r:INSTITUTION_HAS_DEPARTMENT]->"
        "(d:InfonetManaged:Entity:Department) WHERE r.id IN $relationship_ids OR d.id IN $department_ids "
        "RETURN properties(r) AS props, startNode(r).id AS source_id, endNode(r).id AS target_id",
        relationship_ids=sorted(set(candidate_relationship_ids) | {INSTITUTION_REL_ID}),
        department_ids=sorted(set(candidate_department_ids) | {DEPARTMENT_ID}),
    )
    observation_rows = _run(
        tx,
        "MATCH (o:SourceObservation) WHERE o.id IN $ids RETURN properties(o) AS props, labels(o) AS labels",
        ids=observation_ids,
    )
    all_observation_ids = _run(
        tx,
        "MATCH (o:SourceObservation) RETURN count(o) AS total, count(o.id) AS with_id, collect(o.id) AS ids",
    )
    id_rows = _run(
        tx,
        "MATCH (n) WHERE n.id IN $ids RETURN n.id AS id, labels(n) AS labels, properties(n) AS props",
        ids=sorted({INSTITUTION_ID, *observation_ids, *candidate_entity_ids, *candidate_relationship_ids}),
    )
    relationship_id_rows = _run(
        tx,
        "MATCH (x)-[r]->() WHERE r.id IN $ids "
        "RETURN r.id AS id, type(r) AS type, startNode(r).id AS source_id, endNode(r).id AS target_id, properties(r) AS props",
        ids=sorted(set(candidate_relationship_ids) | {INSTITUTION_REL_ID, INSTITUTION_ID}),
    )
    hod_rows = _run(
        tx,
        "MATCH (p:InfonetManaged:Entity:Person)-[r:IS_HOD_OF]->"
        "(d:InfonetManaged:Entity:Department {id: $department_id}) "
        "RETURN p.id AS source_id, d.id AS target_id, properties(r) AS props",
        department_id=DEPARTMENT_ID,
    )
    state = {
        "department": ({**department_rows[0]["props"], "labels": department_rows[0]["labels"]} if department_rows else None),
        "affiliations": affiliation_rows,
        "cse_graph_metrics": cse_graph_rows[0] if cse_graph_rows else {"entities": 0, "relationships": 0},
        "institutions": institution_rows,
        "institution_edges": [row["props"] for row in edge_rows if row["target_id"] == DEPARTMENT_ID],
        "department_institution_edges": edge_rows,
        "observations": observation_rows,
        "all_source_observation_ids": (all_observation_ids[0] if all_observation_ids else {"total": 0, "with_id": 0, "ids": []}),
        "id_matches": id_rows,
        "relationship_id_matches": relationship_id_rows,
        "hod_relationships": hod_rows,
    }
    affiliation_ids = [row.get("props", {}).get("id") for row in state["affiliations"] if row.get("props", {}).get("id")]
    if affiliation_ids:
        state["affiliation_id_matches"] = _run(
            tx,
            "MATCH (a)-[r]->(b) WHERE r.id IN $ids "
            "RETURN r.id AS id, type(r) AS type, startNode(r).id AS source_id, endNode(r).id AS target_id, properties(r) AS props",
            ids=affiliation_ids,
        )
    else:
        state["affiliation_id_matches"] = []
    return state


def preflight(tx: Any, datasets_root: Path = DEFAULT_DATASETS_ROOT) -> dict[str, Any]:
    observations = load_observations()
    datasets = load_department_datasets(datasets_root)
    hod_override = _hod_override()
    flat_observations = [record for rows in observations.values() for record in rows]
    obs_ids = [item["id"] for item in flat_observations]
    if len(obs_ids) != len(set(obs_ids)):
        raise MigrationError("Observation IDs collide across source files")

    constraints, indexes = _constraint_state(tx)
    entity_constraint = [
        c for c in constraints
        if c.get("entityType") == "NODE" and "Entity" in (c.get("labelsOrTypes") or [])
        and "id" in (c.get("properties") or [])
    ]
    if not any(c.get("type") in {"UNIQUENESS", "NODE_PROPERTY_UNIQUENESS"} for c in entity_constraint):
        raise MigrationError("Required uniqueness constraint Entity(id) is missing")
    if not any(
        index.get("entityType") == "NODE"
        and "Entity" in (index.get("labelsOrTypes") or [])
        and "id" in (index.get("properties") or [])
        and index.get("state") == "ONLINE"
        for index in indexes
    ):
        raise MigrationError("Required Entity(id) index is missing or not ONLINE")
    source_obs_constraint = [c for c in constraints if _is_observation_constraint(c)]
    same_name_constraint = [c for c in constraints if c.get("name") == CONSTRAINT_NAME]
    if same_name_constraint and not source_obs_constraint:
        raise MigrationError(f"Constraint name {CONSTRAINT_NAME} is already used by a different constraint")

    if datasets["CSE"]["status"] != "ready" or datasets["CSE"]["department_id"] != DEPARTMENT_ID:
        raise MigrationError("Shared normalized data is missing the existing CSE Department or its preserved ID")
    incoming_entities = [entity for code in SUPPORTED_DEPARTMENTS for entity in datasets[code]["entities"]]
    incoming_relationships = [rel for code in SUPPORTED_DEPARTMENTS for rel in datasets[code]["relationships"]]
    incoming_entity_ids = [entity["id"] for entity in incoming_entities]
    incoming_relationship_ids = [rel["id"] for rel in incoming_relationships]
    if set(incoming_entity_ids) & set(obs_ids) or set(incoming_relationship_ids) & set(obs_ids):
        raise MigrationError("Normalized record IDs collide with source-observation IDs")
    candidate_department_ids = [datasets[code]["department_id"] for code in SUPPORTED_DEPARTMENTS if datasets[code]["department_id"]]
    candidate_relationship_ids = [
        *incoming_relationship_ids,
        *(DEPARTMENT_RELATIONSHIP_IDS[code] for code in SUPPORTED_DEPARTMENTS),
    ]
    if len(candidate_relationship_ids) != len(set(candidate_relationship_ids)):
        raise MigrationError("Department-link or normalized relationship IDs collide")
    if (
        INSTITUTION_ID in obs_ids
        or INSTITUTION_ID in candidate_relationship_ids
        or set(incoming_entity_ids) & set(candidate_relationship_ids)
        or set(candidate_relationship_ids) & set(obs_ids)
    ):
        raise MigrationError("Institution, observation, entity, and relationship IDs must be globally distinct")
    state = _state_query(
        tx, obs_ids, incoming_entity_ids, candidate_relationship_ids, candidate_department_ids,
    )
    _validate_observation_references(observations, datasets)
    dataset_conflicts: dict[str, list[str]] = {code: [] for code in SUPPORTED_DEPARTMENTS}
    existing_observation_ids = state["all_source_observation_ids"].get("ids") or []
    if state["all_source_observation_ids"].get("total", 0) != state["all_source_observation_ids"].get("with_id", 0):
        raise MigrationError("An existing SourceObservation has no ID")
    if len(existing_observation_ids) != len(set(existing_observation_ids)):
        raise MigrationError("Duplicate SourceObservation IDs exist; uniqueness constraint cannot be added safely")
    department = state.get("department")
    if not department or department.get("id") != DEPARTMENT_ID:
        raise MigrationError(f"Expected existing CSE Department {DEPARTMENT_ID} was not found")
    affiliations = state["affiliations"]
    if len(state["hod_relationships"]) != 1:
        raise MigrationError("Configured user-confirmed CSE HOD relationship is missing or duplicated")
    hod = state["hod_relationships"][0]
    if hod.get("source_id") != hod_override["source_id"] or hod.get("target_id") != DEPARTMENT_ID:
        raise MigrationError("Live HOD relationship endpoints differ from the preserved override")
    for key in ("status", "confirmation_source", "confirmed_on"):
        if str(hod.get("props", {}).get(key)) != str(hod_override.get(key)):
            raise MigrationError(f"Live HOD relationship property {key} differs from the preserved override")
    if len(affiliations) != 59:
        raise MigrationError(f"Expected exactly 59 CSE affiliations, found {len(affiliations)}")
    if any(row.get("target_id") != DEPARTMENT_ID for row in affiliations):
        raise MigrationError("An affiliation endpoint does not match the CSE Department")
    affiliation_ids = [row["props"].get("id") for row in affiliations]
    if len(affiliation_ids) != len(set(affiliation_ids)):
        raise MigrationError("Duplicate AFFILIATED_WITH relationship IDs found")
    matches_by_id: dict[str, list[dict[str, Any]]] = {}
    for match in state["affiliation_id_matches"]:
        matches_by_id.setdefault(match.get("id"), []).append(match)
    for row in affiliations:
        props = row["props"]
        matches = matches_by_id.get(props["id"], [])
        if len(matches) != 1 or (
            matches[0].get("type") != AFFILIATION_RELATIONSHIP
            or matches[0].get("source_id") != row["source_id"]
            or matches[0].get("target_id") != row["target_id"]
            or matches[0].get("props") != props
        ):
            raise MigrationError(f"Relationship ID {props['id']} is not unique with its expected type, endpoints, and properties")
    for row in affiliations:
        props = row["props"]
        if not props.get("id") or not official_source_url(props.get("source_url", "")):
            raise MigrationError(f"Affiliation {props.get('id')} has missing ID or unapproved source URL")
        if not props.get("confidence_status"):
            raise MigrationError(f"Affiliation {props['id']} has no original confidence_status")

    if state["institutions"] and len(state["institutions"]) != 1:
        raise MigrationError("Institution ID collision or duplicate Institution nodes")
    expected_institution = {"id": INSTITUTION_ID, "name": "Siddaganga Institute of Technology"}
    for match in state["id_matches"]:
        mid = match.get("id")
        labels = set(match.get("labels") or [])
        props = match.get("props") or {}
        if mid == INSTITUTION_ID and not ({"Entity", "Institution"} <= labels and props == expected_institution):
            raise MigrationError(f"Institution ID collision with incompatible node: {mid}")
        expected_type = "Institution" if mid == INSTITUTION_ID else None
        if mid in {entity["id"] for entity in incoming_entities}:
            expected_type = next(
                entity.get("type") or entity.get("entity_type")
                for entity in incoming_entities if entity["id"] == mid
            )
        if expected_type and not _has_exact_entity_type_label(labels, expected_type):
            raise MigrationError(
                f"Node {mid} must have exactly one canonical entity type label ({expected_type})"
            )
        if mid in obs_ids:
            expected_kind = next(kind for kind, rows in observations.items() if any(row["id"] == mid for row in rows))
            expected_props = _expected_observation(expected_kind, next(row for row in observations[expected_kind] if row["id"] == mid))
            if not ({"InfonetManaged", "SourceObservation", expected_kind} <= labels and "Entity" not in labels and props == expected_props):
                raise MigrationError(f"Source-observation ID collision with incompatible node: {mid}")
    node_matches: dict[str, list[dict[str, Any]]] = {}
    for match in state["id_matches"]:
        node_matches.setdefault(match.get("id"), []).append(match)
    relationship_matches: dict[str, list[dict[str, Any]]] = {}
    for match in state["relationship_id_matches"]:
        relationship_matches.setdefault(match.get("id"), []).append(match)
    expected_relationships = {rel["id"]: rel for rel in incoming_relationships}
    relationship_owner = {rel["id"]: code for code in SUPPORTED_DEPARTMENTS for rel in datasets[code]["relationships"]}
    link_id_to_department = {DEPARTMENT_RELATIONSHIP_IDS[code]: code for code in SUPPORTED_DEPARTMENTS}
    department_id_by_code = {code: datasets[code]["department_id"] for code in SUPPORTED_DEPARTMENTS}
    for relationship_id in {*candidate_relationship_ids, INSTITUTION_REL_ID}:
        if node_matches.get(relationship_id):
            owner = relationship_owner.get(relationship_id, link_id_to_department.get(relationship_id, "CSE"))
            dataset_conflicts[owner].append(f"Relationship ID collides with existing node ID: {relationship_id}")
    for relationship_id, matches in relationship_matches.items():
        owner = relationship_owner.get(relationship_id, "CSE")
        if len(matches) != 1:
            dataset_conflicts[owner].append(f"Relationship ID collision in Neo4j: {relationship_id}")
            continue
        existing = matches[0]
        node_id_match = node_matches.get(relationship_id, [])
        if node_id_match:
            dataset_conflicts[owner].append(f"Relationship ID collides with existing node ID: {relationship_id}")
            continue
        if relationship_id in link_id_to_department:
            code = link_id_to_department[relationship_id]
            if (existing.get("type"), existing.get("source_id"), existing.get("target_id"), existing.get("props")) != (
                "INSTITUTION_HAS_DEPARTMENT", INSTITUTION_ID, department_id_by_code[code], {"id": relationship_id}
            ):
                if code == "CSE":
                    raise MigrationError("Institution-to-CSE relationship ID conflicts with an existing relationship")
                dataset_conflicts[code].append(f"Institution-to-{code} relationship ID conflicts with an existing relationship")
        elif relationship_id in expected_relationships:
            record = expected_relationships[relationship_id]
            expected_type = record.get("relationship_type") or record.get("type")
            expected_props = _relationship_props(record)
            if (
                existing.get("type") != expected_type
                or existing.get("source_id") != record.get("source_id")
                or existing.get("target_id") != record.get("target_id")
                or (owner != "CSE" and any(existing.get("props", {}).get(key) != value for key, value in expected_props.items() if key != "normalized_payload_json"))
            ):
                dataset_conflicts[owner].append(f"Normalized relationship {relationship_id} conflicts with existing Neo4j record")
    if state["institution_edges"] and len(state["institution_edges"]) != 1:
        raise MigrationError("Unexpected duplicate Institution-to-CSE relationships")
    if state["institution_edges"] and state["institution_edges"] != [{"id": INSTITUTION_REL_ID}]:
        raise MigrationError("Existing Institution-to-CSE relationship has unexpected properties")
    seen_obs = {row.get("props", {}).get("id") for row in state["observations"]}
    for code in SUPPORTED_DEPARTMENTS:
        department_id = department_id_by_code[code]
        expected_link_id = DEPARTMENT_RELATIONSHIP_IDS[code]
        linked = [row for row in state["department_institution_edges"] if row.get("target_id") == department_id]
        if len(linked) > 1:
            raise MigrationError(f"Multiple Institution-to-{code} edges exist")
        if linked and (
            linked[0].get("source_id") != INSTITUTION_ID
            or linked[0].get("props") != {"id": expected_link_id}
        ):
            if code == "CSE":
                raise MigrationError("Existing Institution-to-CSE edge conflicts with the crosswalk")
            dataset_conflicts[code].append("Existing Institution-to-department edge conflicts with the crosswalk")
        if expected_link_id in relationship_matches and not linked:
            if code == "CSE":
                raise MigrationError("Institution-to-CSE relationship ID is used on a different edge")
            dataset_conflicts[code].append(f"Institution relationship ID {expected_link_id} is used on a different edge")
    rel_matches_by_id: dict[str, list[dict[str, Any]]] = {}
    for match in state["relationship_id_matches"]:
        rel_matches_by_id.setdefault(match.get("id"), []).append(match)
    department_reports: dict[str, dict[str, Any]] = {}
    created_entity_records: list[dict[str, Any]] = []
    created_relationship_records: list[dict[str, Any]] = []
    created_department_links: list[dict[str, str]] = []
    for code in SUPPORTED_DEPARTMENTS:
        dataset = datasets[code]
        if dataset["status"] != "ready":
            department_reports[code] = {
                "department_id": None,
                "status": "missing_data",
                "input_directory": dataset["directory"],
                "expected_additions": None,
                # Unknown until the source IDs exist; do not imply that the DB
                # contains no matches when we cannot query candidate IDs.
                "existing_matches": None,
                "conflicts": [],
                "provenance_gaps": {"count": 0, "records": []},
                "derived_relationships": {"count": 0, "relationships_by_type": {}},
            }
            continue
        entity_additions = 0
        entity_addition_records: list[dict[str, Any]] = []
        entity_matches = 0
        for entity in dataset["entities"]:
            entity_id = entity["id"]
            entity_type = entity.get("type") or entity.get("entity_type")
            expected_props = _entity_props(entity)
            matches = node_matches.get(entity_id, [])
            if rel_matches_by_id.get(entity_id):
                dataset_conflicts[code].append(f"Entity ID collides with existing relationship ID: {entity_id}")
                continue
            if not matches:
                if code == "CSE":
                    dataset_conflicts[code].append(f"Existing CSE entity ID {entity_id} is missing; refusing to recreate Stage-1 data")
                else:
                    entity_additions += 1
                    entity_addition_records.append(entity)
                continue
            if len(matches) == 1:
                existing = matches[0]
                labels = set(existing.get("labels") or [])
                existing_props = existing.get("props") or {}
                source_props = {key: value for key, value in expected_props.items() if key != "normalized_payload_json"}
                props_match = code == "CSE" or all(existing_props.get(key) == value for key, value in source_props.items())
                if (
                    {"InfonetManaged", "Entity", entity_type} <= labels
                    and _has_exact_entity_type_label(labels, entity_type)
                    and props_match
                ):
                    entity_matches += 1
                    continue
            dataset_conflicts[code].append(f"Entity ID {entity_id} exists with a different type or property value")

        rel_additions = 0
        rel_addition_records: list[dict[str, Any]] = []
        rel_matches = 0
        for relationship in dataset["relationships"]:
            relationship_id = relationship["id"]
            matches = rel_matches_by_id.get(relationship_id, [])
            if not matches:
                if code == "CSE":
                    dataset_conflicts[code].append(f"Existing CSE relationship ID {relationship_id} is missing; refusing to recreate Stage-1 data")
                else:
                    rel_additions += 1
                    rel_addition_records.append(relationship)
                continue
            if len(matches) == 1:
                existing = matches[0]
                expected_type = relationship.get("relationship_type") or relationship.get("type")
                expected_props = _relationship_props(relationship)
                source_props = {key: value for key, value in expected_props.items() if key != "normalized_payload_json"}
                if (
                    existing.get("type") == expected_type
                    and existing.get("source_id") == relationship.get("source_id")
                    and existing.get("target_id") == relationship.get("target_id")
                    and (code == "CSE" or all(existing.get("props", {}).get(key) == value for key, value in source_props.items()))
                ):
                    rel_matches += 1
                    continue
            if not any(relationship_id in conflict for conflict in dataset_conflicts[code]):
                dataset_conflicts[code].append(f"Relationship ID {relationship_id} exists with different type, endpoints, or properties")

        existing_links = [row for row in state["department_institution_edges"] if row.get("target_id") == dataset["department_id"]]
        link_addition = int(not existing_links)
        if code != "CSE":
            created_entity_records.extend(entity_addition_records)
            created_relationship_records.extend(rel_addition_records)
        if link_addition:
            created_department_links.append({
                "department_code": code, "department_id": dataset["department_id"],
                "relationship_id": DEPARTMENT_RELATIONSHIP_IDS[code],
            })
        report_conflicts = dataset_conflicts[code]
        department_reports[code] = {
            "department_id": dataset["department_id"],
            "status": ("existing_cse_preserved" if code == "CSE" and not report_conflicts else "conflict" if report_conflicts else "ready"),
            "expected_additions": {
                "entities": entity_additions,
                "entities_by_type": _counts_by_type(entity_addition_records),
                "normalized_relationships": rel_additions,
                "relationships_by_type": _counts_by_relationship(rel_addition_records),
                "institution_relationship": link_addition,
                **({
                    "affiliation_reclassifications": sum(1 for row in affiliations if row["props"].get("source_acceptance_status") != "accepted_official_source"),
                    "source_observations": sum(1 for oid in obs_ids if oid not in seen_obs),
                } if code == "CSE" else {}),
            },
            "existing_matches": {"entities": entity_matches, "relationships": rel_matches, "institution_relationship": int(not link_addition)},
            "conflicts": report_conflicts,
            "provenance_gaps": {"count": len(dataset["provenance_gaps"]), "records": dataset["provenance_gaps"]},
            "derived_relationships": {
                "count": len(dataset.get("derived_relationships", [])),
                "relationships_by_type": _counts_by_relationship(dataset.get("derived_relationships", [])),
            },
            "name_collision_candidates": dataset["name_collision_candidates"],
        }
    if seen_obs - set(obs_ids):
        raise MigrationError("Unexpected source observations found")
    expected_obs = {
        record["id"]: (kind, _expected_observation(kind, record))
        for kind, records in observations.items() for record in records
    }
    observed_by_id = {row.get("props", {}).get("id"): row for row in state["observations"]}
    for oid, (kind, props) in expected_obs.items():
        existing = observed_by_id.get(oid)
        if existing and (
            not {"InfonetManaged", "SourceObservation", kind} <= set(existing.get("labels") or [])
            or "Entity" in (existing.get("labels") or [])
            or existing.get("props") != props
        ):
            raise MigrationError(f"Existing observation {oid} differs from its source record")
    states = []
    for row in affiliations:
        props = row["props"]
        accepted = props.get("source_acceptance_status") == "accepted_official_source"
        if accepted:
            if (props.get("confidence_status"), props.get("review_status")) != ("inferred_from_source_context", "not_required"):
                raise MigrationError(f"Affiliation {props.get('id')} is partially migrated")
        elif any(key in props for key in ("source_acceptance_status", "review_status", "legacy_confidence_status")):
            raise MigrationError(f"Affiliation {props.get('id')} has a partial or conflicting migration state")
        states.append(accepted)
    if any(states) and not all(states):
        raise MigrationError("Only part of the 59 affiliations has been migrated")
    is_applied = bool(states and all(states))
    obs_present = len(state["observations"]) == len(expected_obs)
    if state["observations"] and not obs_present:
        raise MigrationError("Only part of the source-observation set exists")
    if bool(state["institutions"]) != bool(state["institution_edges"]):
        raise MigrationError("Institution node and Institution-to-CSE relationship are only partially present")
    if bool(state["institutions"]) != is_applied and (state["institutions"] or is_applied):
        raise MigrationError("Institution link and affiliation state indicate a partial migration")

    dataset_inputs: dict[str, dict[str, str]] = {}
    source_root = datasets.get("_source", {})
    for dataset in (datasets[code] for code in SUPPORTED_DEPARTMENTS if datasets[code]["status"] == "ready"):
        for input_file in dataset["input_files"]:
            key = f"normalized_{input_file['name'].replace('/', '_')}"
            if key in dataset_inputs:
                continue
            source_path = Path(source_root["root"])
            if source_path.is_file() and zipfile.is_zipfile(source_path):
                dataset_inputs[key] = {"path": str(source_path), "member": input_file["source"], "sha256": input_file["sha256"]}
            else:
                dataset_inputs[key] = {"path": input_file["source"], "sha256": input_file["sha256"]}
    non_cse_ready = all(datasets[code]["status"] == "ready" and not dataset_conflicts[code] for code in ("ECE", "ISE"))
    all_links_present = all(
        any(edge.get("target_id") == department_id_by_code[code] for edge in state["department_institution_edges"])
        for code in SUPPORTED_DEPARTMENTS if department_id_by_code[code]
    )
    all_imports_present = non_cse_ready and all(
        department_reports[code]["expected_additions"]["entities"] == 0
        and department_reports[code]["expected_additions"]["normalized_relationships"] == 0
        and department_reports[code]["expected_additions"]["institution_relationship"] == 0
        for code in ("ECE", "ISE")
    )

    schema_plan_valid = not same_name_constraint or bool(source_obs_constraint)
    transaction_plan_valid = TRANSACTION_PLAN == {
        "schema": "implicit_session_transaction",
        "data_apply": "managed_write_transaction",
        "data_rollback": "managed_write_transaction",
        "schema_rollback": "implicit_session_transaction",
    }
    rollback_entity_ids = [entity["id"] for entity in created_entity_records]
    rollback_relationship_ids = [relationship["id"] for relationship in created_relationship_records]
    rollback_relationship_ids.extend(link["relationship_id"] for link in created_department_links)
    rollback_observation_ids = [oid for oid in obs_ids if oid not in seen_obs]
    rollback_id_sets = (rollback_entity_ids, rollback_relationship_ids, rollback_observation_ids)
    rollback_plan_valid = all(len(ids) == len(set(ids)) for ids in rollback_id_sets) and not (
        (set(rollback_entity_ids) & set(rollback_relationship_ids))
        or (set(rollback_entity_ids) & set(rollback_observation_ids))
        or (set(rollback_relationship_ids) & set(rollback_observation_ids))
    )
    scope_valid = set(datasets) >= set(SUPPORTED_DEPARTMENTS) and not any(
        datasets[code]["status"] not in {"ready", "missing_data"} for code in SUPPORTED_DEPARTMENTS
    )
    readiness_checks = {
        "scope_valid": scope_valid,
        "datasets_ready": all(datasets[code]["status"] == "ready" for code in SUPPORTED_DEPARTMENTS),
        "no_conflicts": not any(dataset_conflicts.values()),
        "schema_plan_valid": schema_plan_valid,
        "transaction_plan_valid": transaction_plan_valid,
        "rollback_plan_valid": rollback_plan_valid,
        "observations_valid": True,
        "cse_preservation_valid": (
            len(affiliations) == 59
            and len(set(row["props"].get("id") for row in affiliations)) == 59
            and len(state["hod_relationships"]) == 1
            and not dataset_conflicts["CSE"]
            and department_reports["CSE"]["existing_matches"]["entities"] == len(datasets["CSE"]["entities"])
            and department_reports["CSE"]["existing_matches"]["relationships"] == len(datasets["CSE"]["relationships"])
        ),
    }
    ready = all(readiness_checks.values())
    manifest = {
        "migration": "institution_cse_ece_ise_v2",
        "crosswalk": {
            "institution_id": INSTITUTION_ID,
            "institution_department_relationship_id": INSTITUTION_REL_ID,
            "department_id": DEPARTMENT_ID,
        },
        "inputs": {
            **{kind: {"path": str(path.relative_to(ROOT)), "sha256": _sha256(path)} for kind, path in OBSERVATION_SOURCES.items()},
            **dataset_inputs,
            "migration_crosswalk": {"path": "backend/config/migration_crosswalk.json", "sha256": _sha256(BACKEND / "config/migration_crosswalk.json")},
            "official_sources": {"path": "backend/config/official_sources.json", "sha256": _sha256(BACKEND / "config/official_sources.json")},
            "hod_override": {"path": str(PRESERVED_HOD_OVERRIDE.relative_to(ROOT)), "sha256": _sha256(PRESERVED_HOD_OVERRIDE)},
        },
        "before": {
            "department": department,
            "affiliations": affiliations,
            "institutions": state["institutions"],
            "institution_edges": state["institution_edges"],
            "observations": state["observations"],
            "id_matches": state["id_matches"],
            "relationship_id_matches": state["relationship_id_matches"],
            "department_institution_edges": state["department_institution_edges"],
            "hod_relationships": state["hod_relationships"],
        },
        "dataset_root": str(datasets_root.resolve()),
        "department_datasets": datasets,
        "department_report": department_reports,
        "institution_report": {
            "id": INSTITUTION_ID,
            "expected_additions": int(not state["institutions"]),
            "existing_matches": len(state["institutions"]),
        },
        "datasets_ready": ready,
        "ready": ready,
        "readiness_checks": readiness_checks,
        "execution_plan": {
            "schema_operations": "Neo4j implicit session.run transactions, inspected before and after",
            "data_apply": "one managed execute_write transaction",
            "data_rollback": "one managed execute_write transaction",
            "schema_rollback": "separate implicit session.run transaction, migration-owned constraint only",
            "filesystem_manifest_is_atomic_with_neo4j": False,
        },
        "created_entity_records": created_entity_records,
        "created_relationship_records": created_relationship_records,
        "created_department_links": created_department_links,
        "observation_ids": obs_ids,
        "source_observations": observations,
        "source_observation_constraint_exists": bool(source_obs_constraint),
        "schema_created_by_migration": False,
        "already_applied": is_applied and bool(state["institutions"]) and obs_present and all_imports_present and all_links_present,
        "cse_migration_applied": is_applied and bool(state["institutions"]) and obs_present and any(edge.get("target_id") == DEPARTMENT_ID for edge in state["department_institution_edges"]),
        "created_observation_ids": [oid for oid in obs_ids if oid not in seen_obs],
        "indexes": indexes,
    }
    return manifest


def _preimage_fingerprint(manifest: dict[str, Any]) -> str:
    before = manifest["before"]
    stable = {
        key: before.get(key)
        for key in ("department", "institutions", "institution_edges", "observations", "hod_relationships", "id_matches", "relationship_id_matches", "department_institution_edges")
    }
    stable["affiliations"] = sorted(before["affiliations"], key=lambda row: row["props"].get("id", ""))
    encoded = json.dumps(stable, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _hod_relationships_match(expected: Any, actual: list[dict[str, Any]]) -> bool:
    if isinstance(expected, dict):
        expected = [expected]
    if not isinstance(expected, list) or len(expected) != 1 or len(actual) != 1:
        return False

    expected_row = expected[0]
    actual_row = actual[0]

    if (
        actual_row.get("source_id") != expected_row.get("source_id")
        or actual_row.get("target_id") != expected_row.get("target_id")
    ):
        return False

    expected_props = expected_row.get("props", {})
    actual_props = actual_row.get("props", {})

    def normalize(value: Any) -> Any:
        if hasattr(value, "iso_format"):
            return value.iso_format()
        return value

    return all(
        normalize(actual_props.get(key)) == normalize(value)
        for key, value in expected_props.items()
    )


def _expected_observation(kind: str, record: dict[str, Any]) -> dict[str, Any]:
    scalar_props: dict[str, Any] = {}
    for key, value in record.items():
        if key == "id" or isinstance(value, dict) or value is None:
            continue
        # Neo4j accepts scalar values and homogeneous primitive lists.
        if isinstance(value, (str, int, float, bool)) or (
            isinstance(value, list) and all(isinstance(item, (str, int, float, bool)) for item in value)
        ):
            scalar_props[key] = value
    scalar_props.update({
        "id": record["id"],
        "observation_type": kind,
        "source_payload_json": json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":")),
    })
    for key, value in record.items():
        if isinstance(value, dict):
            scalar_props[f"{key}_json"] = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return scalar_props


def _validate_observation_references(
    observations: dict[str, list[dict[str, Any]]],
    datasets: dict[str, dict[str, Any]],
) -> None:
    entity_types = {
        entity["id"]: entity.get("type") or entity.get("entity_type")
        for code in SUPPORTED_DEPARTMENTS
        for entity in datasets[code]["entities"]
    }
    relationship_ids = {
        relationship["id"]
        for code in SUPPORTED_DEPARTMENTS
        for relationship in datasets[code]["relationships"]
    }
    for record in observations.get("ProgramConflict", []):
        for entity_id in record.get("conflicting_entity_ids", []):
            if entity_types.get(entity_id) != "Program":
                raise MigrationError(
                    f"ProgramConflict {record['id']} references missing or non-Program entity {entity_id}"
                )
        for relationship_id in record.get("conflicting_relationship_ids", []):
            if relationship_id not in relationship_ids:
                raise MigrationError(
                    f"ProgramConflict {record['id']} references missing relationship {relationship_id}"
                )
    for record in observations.get("HodClaim", []):
        department_id = record.get("department_id")
        if department_id and entity_types.get(department_id) != "Department":
            raise MigrationError(
                f"HodClaim {record['id']} references missing or non-Department entity {department_id}"
            )
        for entity_id in record.get("person_entity_ids", []):
            if entity_types.get(entity_id) != "Person":
                raise MigrationError(
                    f"HodClaim {record['id']} references missing or non-Person entity {entity_id}"
                )
        for relationship_id in record.get("relationship_ids", []):
            if relationship_id not in relationship_ids:
                raise MigrationError(
                    f"HodClaim {record['id']} references missing relationship {relationship_id}"
                )
    suffix_types = {
        "_department_id": "Department", "_person_id": "Person", "_program_id": "Program",
        "_laboratory_id": "Laboratory", "_facility_id": "Facility",
        "_specialization_id": "Specialization",
    }
    for kind, records in observations.items():
        for record in records:
            for key, value in record.items():
                if key.endswith("_relationship_id") and isinstance(value, str):
                    if value not in relationship_ids:
                        raise MigrationError(f"{kind} {record['id']} references missing relationship {value}")
                elif key.endswith("_relationship_ids") and isinstance(value, list):
                    missing = [item for item in value if item not in relationship_ids]
                    if missing:
                        raise MigrationError(f"{kind} {record['id']} references missing relationships {missing}")
                else:
                    expected_type = next((entity_type for suffix, entity_type in suffix_types.items() if key.endswith(suffix)), None)
                    if not expected_type:
                        continue
                    values = value if isinstance(value, list) else [value]
                    missing = [item for item in values if isinstance(item, str) and entity_types.get(item) != expected_type]
                    if missing:
                        raise MigrationError(
                            f"{kind} {record['id']} references missing or non-{expected_type} entities {missing}"
                        )


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _record_phase(
    manifest: dict[str, Any], phase: str, *, outcome: str = "completed", details: str | None = None
) -> None:
    phases = manifest.setdefault("phases", {})
    phases[phase] = {"outcome": outcome, "timestamp": _utc_now()}
    if details:
        phases[phase]["details"] = details
    manifest["last_completed_phase"] = phase if outcome == "completed" else manifest.get("last_completed_phase")
    manifest["updated_at"] = _utc_now()


def _write_manifest(path: Path, manifest: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_name(path.name + ".tmp")
    temp_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    os.replace(temp_path, path)


def _record_prewrite_failure(path: Path, existing: dict[str, Any] | None, exc: Exception) -> None:
    failure = {
        "timestamp": _utc_now(), "error_type": type(exc).__name__, "message": str(exc),
        "database_modified": False,
    }
    if existing and "before" in existing:
        existing.setdefault("attempts", []).append({"status": "migration_failed", "failure_details": failure})
        existing.setdefault("phases", {}).setdefault("migration_failed", {
            "outcome": "failed", "timestamp": failure["timestamp"], "details": failure["message"],
        })
        _write_manifest(path, existing)
        return
    audit = existing or {"migration": "institution_cse_ece_ise_v2", "manifest_version": 2}
    audit["status"] = "migration_failed"
    audit["failure_details"] = failure
    audit["last_completed_phase"] = None
    audit.setdefault("phases", {})["migration_failed"] = {
        "outcome": "failed", "timestamp": failure["timestamp"], "details": failure["message"],
    }
    _write_manifest(path, audit)


def _abort_prewrite(path: Path, existing: dict[str, Any] | None, message: str) -> None:
    error = MigrationError(message)
    _record_prewrite_failure(path, existing, error)
    raise error


def _is_observation_constraint(constraint: dict[str, Any]) -> bool:
    return (
        constraint.get("entityType") == "NODE"
        and "SourceObservation" in (constraint.get("labelsOrTypes") or [])
        and constraint.get("properties") == ["id"]
        and constraint.get("type") in {"UNIQUENESS", "NODE_PROPERTY_UNIQUENESS"}
    )


def _has_exact_entity_type_label(labels: list[str] | set[str], expected_type: str) -> bool:
    return (set(labels) & set(CANONICAL_ENTITY_TYPES)) == {expected_type}


def _apply_tx(tx: Any, manifest: dict[str, Any]) -> None:
    if not manifest.get("datasets_ready"):
        raise MigrationError("ECE and ISE normalized inputs are missing or conflicted; no migration writes allowed")
    existing_institution = manifest["before"]["institutions"]
    institution_props = {"id": INSTITUTION_ID, "name": "Siddaganga Institute of Technology"}
    if not existing_institution:
        created = _run(tx, "CREATE (i:InfonetManaged:Entity:Institution $props) RETURN count(i) AS created", props=institution_props)
        if not created or created[0].get("created") != 1:
            raise MigrationError("Institution node was not created exactly once")

    for row in manifest["before"]["affiliations"]:
        old = row["props"]
        expected_legacy = old.get("legacy_confidence_status", old.get("confidence_status"))
        if old.get("source_acceptance_status") == "accepted_official_source":
            if (old.get("confidence_status"), old.get("review_status"), old.get("legacy_confidence_status")) != (
                "inferred_from_source_context", "not_required", expected_legacy
            ):
                raise MigrationError(f"Affiliation {old['id']} is partially or inconsistently migrated")
            continue
        result = _run(
            tx,
            "MATCH (a:InfonetManaged:Entity {id: $source_id})-[r:AFFILIATED_WITH {id: $id}]->(d:InfonetManaged:Entity:Department {id: $department_id}) "
            "WHERE size(keys(r)) = size(keys($original_props)) "
            "AND all(k IN keys($original_props) WHERE r[k] = $original_props[k]) "
            "AND r.source_url = $source_url AND r.confidence_status = $old_confidence "
            "SET r.source_acceptance_status = 'accepted_official_source', "
            "    r.confidence_status = 'inferred_from_source_context', "
            "    r.review_status = 'not_required', r.legacy_confidence_status = $old_confidence "
            "RETURN count(r) AS updated",
            id=old["id"], source_id=row["source_id"], department_id=DEPARTMENT_ID,
            source_url=old["source_url"], old_confidence=old["confidence_status"], original_props=old,
        )
        if not result or result[0].get("updated") != 1:
            raise MigrationError(f"Affiliation {old['id']} was not matched exactly once")

    for entity in manifest.get("created_entity_records", []):
        entity_type = entity.get("type") or entity.get("entity_type")
        if entity_type not in CANONICAL_ENTITY_TYPES:
            raise MigrationError(f"Unsupported entity label at apply time: {entity_type}")
        result = _run(
            tx,
            f"CREATE (n:InfonetManaged:Entity:{entity_type} $props) RETURN count(n) AS created",
            props=_entity_props(entity),
        )
        if not result or result[0].get("created") != 1:
            raise MigrationError(f"Entity {entity['id']} was not created exactly once")

    # Department nodes come from the normalized bundles, so create them before
    # linking them to the Institution.
    for link in manifest.get("created_department_links", []):
        result = _run(
            tx,
            "MATCH (i:InfonetManaged:Entity:Institution {id: $institution_id}), "
            "(d:InfonetManaged:Entity:Department {id: $department_id}) "
            "CREATE (i)-[r:INSTITUTION_HAS_DEPARTMENT {id: $relationship_id}]->(d) RETURN count(r) AS created",
            institution_id=INSTITUTION_ID, department_id=link["department_id"], relationship_id=link["relationship_id"],
        )
        if not result or result[0].get("created") != 1:
            raise MigrationError(f"Institution-to-{link['department_code']} relationship was not created exactly once")

    for relationship in manifest.get("created_relationship_records", []):
        relationship_type = relationship.get("relationship_type") or relationship.get("type")
        if relationship_type not in RELATIONSHIP_DIRECTIONS:
            raise MigrationError(f"Unsupported relationship type at apply time: {relationship_type}")
        result = _run(
            tx,
            f"MATCH (a:InfonetManaged:Entity {{id: $source_id}}), (b:InfonetManaged:Entity {{id: $target_id}}) "
            f"CREATE (a)-[r:{relationship_type} $props]->(b) RETURN count(r) AS created",
            source_id=relationship["source_id"], target_id=relationship["target_id"],
            props=_relationship_props(relationship),
        )
        if not result or result[0].get("created") != 1:
            raise MigrationError(f"Relationship {relationship['id']} was not created exactly once")

    observations = manifest["source_observations"]
    for kind, records in observations.items():
        subtype = kind
        for record in records:
            props = _expected_observation(subtype, record)
            if not any(row.get("id") == record["id"] for row in manifest["before"]["observations"]):
                _run(tx, f"CREATE (o:InfonetManaged:SourceObservation:{subtype} $props)", props=props)


def verify_state(tx: Any, manifest: dict[str, Any]) -> dict[str, Any]:
    datasets_root = Path(manifest.get("dataset_root", str(DEFAULT_DATASETS_ROOT)))
    fresh = preflight(tx, datasets_root)
    datasets = manifest["department_datasets"]
    entities = [entity for code in ("ECE", "ISE") for entity in datasets[code]["entities"]]
    relationships = [rel for code in ("ECE", "ISE") for rel in datasets[code]["relationships"]]
    department_ids = [datasets[code]["department_id"] for code in ("ECE", "ISE") if datasets[code]["department_id"]]
    link_ids = list(DEPARTMENT_RELATIONSHIP_IDS.values())
    relationship_ids = [rel["id"] for rel in relationships] + link_ids
    state = _state_query(
        tx, manifest["observation_ids"], [entity["id"] for entity in entities], relationship_ids, department_ids,
    )
    errors: list[str] = []
    for input_record in manifest.get("inputs", {}).values():
        try:
            current_hash = _input_sha256(input_record)
        except (OSError, KeyError, zipfile.BadZipFile):
            current_hash = None
        if current_hash != input_record["sha256"]:
            errors.append(f"migration input changed: {input_record['path']}")
    if not _hod_relationships_match(manifest["before"]["hod_relationships"], state["hod_relationships"]):
        errors.append("user-confirmed HOD relationship changed")
    if len(state["institutions"]) != 1:
        errors.append("expected one Institution")
    elif state["institutions"][0].get("props", {}).get("name") != "Siddaganga Institute of Technology":
        errors.append("Institution name does not match")
    if len(state["institution_edges"]) != 1 or state["institution_edges"][0].get("id") != INSTITUTION_REL_ID:
        errors.append("Institution-to-CSE relationship missing or incorrect")
    for code in SUPPORTED_DEPARTMENTS:
        dept_id = DEPARTMENT_ID if code == "CSE" else datasets[code]["department_id"]
        if not dept_id:
            errors.append(f"{code} normalized dataset is missing")
            continue
        edges = [edge for edge in state["department_institution_edges"] if edge.get("target_id") == dept_id]
        if len(edges) != 1 or edges[0].get("source_id") != INSTITUTION_ID or edges[0].get("props") != {"id": DEPARTMENT_RELATIONSHIP_IDS[code]}:
            errors.append(f"Institution-to-{code} relationship missing or incorrect")
    affiliations = state["affiliations"]
    if len(affiliations) != 59:
        errors.append(f"expected 59 affiliation relationships, found {len(affiliations)}")
    original_by_id = {row["props"]["id"]: row for row in manifest["before"]["affiliations"]}
    for row in affiliations:
        props = row["props"]
        if (props.get("source_acceptance_status"), props.get("confidence_status"), props.get("review_status")) != (
            "accepted_official_source", "inferred_from_source_context", "not_required"
        ):
            errors.append(f"affiliation {props.get('id')} has incorrect acceptance state")
        if not props.get("legacy_confidence_status"):
            errors.append(f"affiliation {props.get('id')} lost legacy confidence")
        if props.get("independent_source_verified") is True:
            errors.append(f"affiliation {props.get('id')} was incorrectly marked independently verified")
        original = original_by_id.get(props.get("id"))
        if original is None or original["source_id"] != row["source_id"] or original["target_id"] != row["target_id"]:
            errors.append(f"affiliation {props.get('id')} ID or endpoints changed")
        else:
            expected_props = dict(original["props"])
            expected_props.update({
                "source_acceptance_status": "accepted_official_source",
                "confidence_status": "inferred_from_source_context",
                "review_status": "not_required",
                "legacy_confidence_status": original["props"].get(
                    "legacy_confidence_status", original["props"].get("confidence_status")
                ),
            })
            if props != expected_props:
                errors.append(f"affiliation {props.get('id')} has unexpected property changes")
    expected = {record["id"]: (kind, _expected_observation(kind, record)) for kind, records in manifest["source_observations"].items() for record in records}
    observed = {item.get("props", {}).get("id"): item for item in state["observations"]}
    if set(observed) != set(expected):
        errors.append("source-observation IDs do not match source files")
    for oid, (kind, props) in expected.items():
        actual = observed.get(oid)
        if (
            actual is None
            or not {"InfonetManaged", "SourceObservation", kind} <= set(actual.get("labels", []))
            or "Entity" in actual.get("labels", [])
            or actual.get("props", {}).get("source_payload_json") != props["source_payload_json"]
        ):
            errors.append(f"source observation {oid} is missing or payload differs")
    node_matches: dict[str, list[dict[str, Any]]] = {}
    for row in state["id_matches"]:
        node_matches.setdefault(row.get("id"), []).append(row)
    for entity in entities:
        entity_type = entity.get("type") or entity.get("entity_type")
        matches = node_matches.get(entity["id"], [])
        expected_props = {key: value for key, value in _entity_props(entity).items() if key != "normalized_payload_json"}
        if (
            len(matches) != 1
            or not {"InfonetManaged", "Entity", entity_type} <= set(matches[0].get("labels", []))
            or not _has_exact_entity_type_label(matches[0].get("labels", []), entity_type)
            or any(matches[0].get("props", {}).get(key) != value for key, value in expected_props.items())
        ):
            errors.append(f"normalized entity {entity['id']} is missing or inconsistent")
    relationship_matches: dict[str, list[dict[str, Any]]] = {}
    for row in state["relationship_id_matches"]:
        relationship_matches.setdefault(row.get("id"), []).append(row)
    for relationship in relationships:
        rid = relationship["id"]
        rtype = relationship.get("relationship_type") or relationship.get("type")
        expected_props = {key: value for key, value in _relationship_props(relationship).items() if key != "normalized_payload_json"}
        matches = relationship_matches.get(rid, [])
        if len(matches) != 1 or matches[0].get("type") != rtype or matches[0].get("source_id") != relationship.get("source_id") or matches[0].get("target_id") != relationship.get("target_id") or any(matches[0].get("props", {}).get(key) != value for key, value in expected_props.items()):
            errors.append(f"normalized relationship {rid} is missing or inconsistent")
    if errors:
        raise MigrationError("Post-migration verification failed: " + "; ".join(errors))
    return {
        "ok": True, "institution_count": 1, "affiliation_count": len(affiliations),
        "observation_count": len(observed), "imported_entity_count": len(entities),
        "imported_relationship_count": len(relationships), "department_report": fresh["department_report"],
    }


def rollback_tx(tx: Any, manifest: dict[str, Any]) -> None:
    """Undo only records and property changes created by this migration run."""
    datasets = manifest["department_datasets"]
    entities = [entity for code in ("ECE", "ISE") for entity in datasets[code]["entities"]]
    relationships = [rel for code in ("ECE", "ISE") for rel in datasets[code]["relationships"]]
    department_ids = [datasets[code]["department_id"] for code in ("ECE", "ISE") if datasets[code]["department_id"]]
    current = _state_query(
        tx, manifest["observation_ids"], [entity["id"] for entity in entities],
        [rel["id"] for rel in relationships] + list(DEPARTMENT_RELATIONSHIP_IDS.values()), department_ids,
    )
    if not _hod_relationships_match(manifest["before"]["hod_relationships"], current["hod_relationships"]):
        raise MigrationError("HOD relationship changed since migration; refusing rollback")
    if len(current["affiliations"]) != len(manifest["before"]["affiliations"]):
        raise MigrationError("Affiliation count changed since migration; refusing rollback")
    before_by_id = {row["props"]["id"]: row["props"] for row in manifest["before"]["affiliations"]}
    for row in current["affiliations"]:
        props = row["props"]
        old = before_by_id.get(props.get("id"))
        if old is None:
            raise MigrationError("Unexpected affiliation found; refusing rollback")
        expected = dict(old)
        if old.get("source_acceptance_status") != "accepted_official_source":
            expected.update({
                "source_acceptance_status": "accepted_official_source",
                "confidence_status": "inferred_from_source_context",
                "review_status": "not_required",
                "legacy_confidence_status": old.get("legacy_confidence_status", old.get("confidence_status")),
            })
        if props != expected:
            raise MigrationError(f"Affiliation {props.get('id')} changed since migration; refusing rollback")
    if len(current["institutions"]) != 1:
        raise MigrationError("Institution node is absent or duplicated; refusing rollback")
    original_institutions = manifest["before"]["institutions"]
    if original_institutions:
        if current["institutions"] != original_institutions:
            raise MigrationError("Pre-existing Institution changed; refusing rollback")
    elif current["institutions"][0].get("props") != {"id": INSTITUTION_ID, "name": "Siddaganga Institute of Technology"}:
        raise MigrationError("Migration-created Institution changed; refusing rollback")
    for link in manifest.get("created_department_links", []):
        links = [row for row in current["department_institution_edges"] if row.get("target_id") == link["department_id"]]
        if len(links) != 1 or links[0].get("source_id") != INSTITUTION_ID or links[0].get("props") != {"id": link["relationship_id"]}:
            raise MigrationError(f"Institution-to-{link['department_code']} relationship changed; refusing rollback")
    expected_observations = {
        record["id"]: (kind, _expected_observation(kind, record))
        for kind, records in manifest["source_observations"].items() for record in records
    }
    current_obs_by_id = {row["props"].get("id"): row for row in current["observations"]}
    for row in current["observations"]:
        oid = row["props"].get("id")
        expected = expected_observations.get(oid)
        if (
            expected is None or row["props"] != expected[1]
            or not {"InfonetManaged", "SourceObservation", expected[0]} <= set(row["labels"])
            or "Entity" in row["labels"]
        ):
            raise MigrationError(f"Observation {oid} changed since migration; refusing rollback")
    for row in manifest["before"]["affiliations"]:
        old = row["props"]
        if old.get("source_acceptance_status") == "accepted_official_source":
            continue
        restored = _run(
            tx,
            "MATCH (a:InfonetManaged:Entity {id: $source_id})-[r:AFFILIATED_WITH {id: $id}]->(d:InfonetManaged:Entity:Department {id: $target_id}) "
            "WHERE size(keys(r)) = size(keys($expected_props)) "
            "AND all(k IN keys($expected_props) WHERE r[k] = $expected_props[k]) "
            "SET r = $original_props RETURN count(r) AS restored",
            id=old["id"], original_props=old,
            source_id=row["source_id"], target_id=row["target_id"],
            expected_props={**old,
                "source_acceptance_status": "accepted_official_source",
                "confidence_status": "inferred_from_source_context",
                "review_status": "not_required",
                "legacy_confidence_status": old.get("legacy_confidence_status", old.get("confidence_status")),
            },
        )
        if not restored or restored[0].get("restored") != 1:
            raise MigrationError(f"Affiliation {old['id']} changed during rollback; refusing partial restoration")
    for relationship in manifest.get("created_relationship_records", []):
        relationship_type = relationship.get("relationship_type") or relationship.get("type")
        props = _relationship_props(relationship)
        deleted = _run(
            tx,
            f"MATCH (a:InfonetManaged:Entity {{id: $source_id}})-[r:{relationship_type} {{id: $id}}]->(b:InfonetManaged:Entity {{id: $target_id}}) "
            "WHERE size(keys(r)) = size(keys($props)) AND all(k IN keys($props) WHERE r[k] = $props[k]) "
            "DELETE r RETURN count(r) AS deleted",
            source_id=relationship["source_id"], target_id=relationship["target_id"], id=relationship["id"], props=props,
        )
        if not deleted or deleted[0].get("deleted") != 1:
            raise MigrationError(f"Migration-created relationship {relationship['id']} changed; refusing rollback")
    for link in manifest.get("created_department_links", []):
        deleted = _run(
            tx,
            "MATCH (i:InfonetManaged:Entity:Institution {id: $institution_id})-[r:INSTITUTION_HAS_DEPARTMENT {id: $relationship_id}]->"
            "(d:InfonetManaged:Entity:Department {id: $department_id}) "
            "WHERE size(keys(r)) = size(keys($props)) AND all(k IN keys($props) WHERE r[k] = $props[k]) "
            "DELETE r RETURN count(r) AS deleted",
            institution_id=INSTITUTION_ID, department_id=link["department_id"],
            relationship_id=link["relationship_id"], props={"id": link["relationship_id"]},
        )
        if not deleted or deleted[0].get("deleted") != 1:
            raise MigrationError(f"Migration-created Institution-to-{link['department_code']} edge changed")
    for entity in manifest.get("created_entity_records", []):
        entity_type = entity.get("type") or entity.get("entity_type")
        props = _entity_props(entity)
        deleted = _run(
            tx,
            f"MATCH (n:InfonetManaged:Entity:{entity_type} {{id: $id}}) "
            "WHERE size(keys(n)) = size(keys($props)) AND all(k IN keys($props) WHERE n[k] = $props[k]) "
            "AND size([label IN labels(n) WHERE label IN $canonical_types]) = 1 "
            "AND NOT (n)--() DELETE n RETURN count(n) AS deleted",
            id=entity["id"], props=props, canonical_types=sorted(CANONICAL_ENTITY_TYPES),
        )
        if not deleted or deleted[0].get("deleted") != 1:
            raise MigrationError(f"Migration-created entity {entity['id']} changed or acquired other relationships")
    created_observation_ids = set(manifest.get("created_observation_ids", []))
    observation_types = {
        record["id"]: kind
        for kind, records in manifest["source_observations"].items()
        for record in records
    }
    deleted_observation_count = 0
    for kind in manifest["source_observations"]:
        ids = sorted(oid for oid in created_observation_ids if observation_types.get(oid) == kind)
        if not ids:
            continue
        deleted_observations = _run(
            tx,
            f"MATCH (o:InfonetManaged:SourceObservation:{kind}) WHERE o.id IN $observation_ids "
            "AND NOT 'Entity' IN labels(o) DELETE o RETURN count(o) AS deleted",
            observation_ids=ids,
        )
        deleted_observation_count += deleted_observations[0].get("deleted", 0) if deleted_observations else 0
    if deleted_observation_count != len(created_observation_ids):
        raise MigrationError("Not all migration-owned observations were removed")
    if not original_institutions:
        deleted_institution = _run(
            tx,
            "MATCH (i:InfonetManaged:Entity:Institution {id: $id}) "
            "WHERE properties(i) = $props AND NOT (i)--() DELETE i RETURN count(i) AS deleted",
            id=INSTITUTION_ID, props={"id": INSTITUTION_ID, "name": "Siddaganga Institute of Technology"},
        )
        if not deleted_institution or deleted_institution[0].get("deleted") != 1:
            raise MigrationError("Migration-created Institution has other links or changed")


def _ensure_observation_constraint(session: Any, manifest: dict[str, Any], manifest_path: Path) -> None:
    """Inspect, create, and verify the observation constraint outside data txs."""
    constraints, _ = session.execute_read(_constraint_state)
    named = [constraint for constraint in constraints if constraint.get("name") == CONSTRAINT_NAME]
    valid = [constraint for constraint in constraints if _is_observation_constraint(constraint)]
    if named and not valid:
        raise MigrationError(f"Constraint name {CONSTRAINT_NAME} is already used by another schema object")
    if valid:
        if not manifest.get("phases", {}).get("schema_created"):
            _record_phase(manifest, "schema_already_present")
            manifest["schema_created_by_migration"] = False
        manifest["source_observation_constraint_exists"] = True
        _record_phase(manifest, "schema_check_completed")
        _write_manifest(manifest_path, manifest)
        return

    _record_phase(manifest, "schema_check_completed")
    _record_phase(manifest, "schema_creation_started", outcome="started")
    _write_manifest(manifest_path, manifest)
    # session.run uses Neo4j's implicit transaction, which is required for DDL.
    session.run(
        f"CREATE CONSTRAINT {CONSTRAINT_NAME} IF NOT EXISTS "
        "FOR (n:SourceObservation) REQUIRE n.id IS UNIQUE"
    ).consume()
    constraints_after, _ = session.execute_read(_constraint_state)
    if not any(_is_observation_constraint(constraint) for constraint in constraints_after):
        raise MigrationError("SourceObservation(id) uniqueness constraint was not created")
    manifest["source_observation_constraint_exists"] = True
    manifest["schema_created_by_migration"] = True
    _record_phase(manifest, "schema_created")
    _write_manifest(manifest_path, manifest)


def _remove_migration_constraint(session: Any, manifest: dict[str, Any], manifest_path: Path) -> None:
    """Remove only a constraint positively recorded as created by this migration."""
    if not manifest.get("schema_created_by_migration"):
        return
    constraints, _ = session.execute_read(_constraint_state)
    named = [constraint for constraint in constraints if constraint.get("name") == CONSTRAINT_NAME]
    if not named:
        return
    if len(named) != 1 or not _is_observation_constraint(named[0]):
        raise MigrationError("Recorded migration constraint changed; refusing schema rollback")
    rows = session.execute_read(
        lambda tx: _run(tx, "MATCH (o:SourceObservation) RETURN count(o) AS count")
    )
    if rows and rows[0].get("count", 0) != 0:
        manifest["schema_constraint_retained_due_to_other_observations"] = True
        _write_manifest(manifest_path, manifest)
        return
    session.run(f"DROP CONSTRAINT {CONSTRAINT_NAME} IF EXISTS").consume()
    remaining, _ = session.execute_read(_constraint_state)
    if any(constraint.get("name") == CONSTRAINT_NAME for constraint in remaining):
        raise MigrationError("Migration-created observation constraint remains after rollback")
    manifest["source_observation_constraint_exists"] = False
    _record_phase(manifest, "schema_removed_after_rollback")
    _write_manifest(manifest_path, manifest)


def _run_apply_phases(
    session: Any,
    manifest: dict[str, Any],
    manifest_path: Path,
    apply_callback: Callable[[Any], Any],
    verify_callback: Callable[[Any], Any],
) -> None:
    try:
        _ensure_observation_constraint(session, manifest, manifest_path)
        _record_phase(manifest, "data_transaction_started", outcome="started")
        _write_manifest(manifest_path, manifest)
        session.execute_write(apply_callback)
        _record_phase(manifest, "data_transaction_committed")
        manifest["data_transaction_committed"] = True
        _write_manifest(manifest_path, manifest)
        session.execute_read(verify_callback)
        _record_phase(manifest, "verification_completed")
        _record_phase(manifest, "migration_completed")
        manifest["status"] = "migration_completed"
        manifest["failure_details"] = None
        _write_manifest(manifest_path, manifest)
    except Exception as exc:
        manifest["status"] = "migration_failed"
        if manifest.get("data_transaction_committed") or manifest.get("schema_created_by_migration"):
            modified_state: bool | None = True
        elif manifest.get("phases", {}).get("schema_creation_started"):
            modified_state = None
        else:
            modified_state = False
        manifest["failure_details"] = {
            "timestamp": _utc_now(), "error_type": type(exc).__name__, "message": str(exc),
            "database_modified": modified_state,
            "requires_live_state_inspection": modified_state is None,
            "last_completed_phase": manifest.get("last_completed_phase"),
        }
        _record_phase(manifest, "migration_failed", outcome="failed", details=str(exc))
        _write_manifest(manifest_path, manifest)
        raise


def _read_manifest(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise MigrationError(f"Migration manifest not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def main(argv: list[str] | None = None, *, driver_factory: Callable[..., Any] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--preflight", action="store_true", help="perform read-only checks (default)")
    modes.add_argument("--apply", action="store_true", help="apply the migration")
    modes.add_argument("--verify", action="store_true", help="verify an applied migration")
    modes.add_argument("--rollback", action="store_true", help="restore migration changes from manifest")
    parser.add_argument("--manifest", type=Path, default=MANIFEST_PATH)
    parser.add_argument("--datasets-root", type=Path, default=DEFAULT_DATASETS_ROOT)
    args = parser.parse_args(argv)

    try:
        settings = get_settings()
        if driver_factory is None:
            from neo4j import GraphDatabase
            driver_factory = GraphDatabase.driver
        driver = driver_factory(settings.neo4j_uri, auth=(settings.neo4j_username, settings.neo4j_password))
        preflight_exit_code = 0
        try:
            with driver.session(database=settings.neo4j_database) as session:
                if args.apply:
                    stored_manifest = _read_manifest(args.manifest) if args.manifest.exists() else None
                    try:
                        manifest = session.execute_read(lambda tx: preflight(tx, args.datasets_root))
                    except Exception as exc:
                        _record_prewrite_failure(args.manifest, stored_manifest, exc)
                        raise
                    if not manifest["datasets_ready"]:
                        error = MigrationError("Preflight safety checks failed; refusing to write")
                        _record_prewrite_failure(args.manifest, stored_manifest, error)
                        raise error
                    if stored_manifest:
                        if stored_manifest.get("migration") == "first_institution_v1":
                            if not manifest.get("cse_migration_applied"):
                                _abort_prewrite(args.manifest, stored_manifest, "Legacy Institution migration manifest does not match the current CSE graph")
                            manifest["prior_first_institution_manifest"] = stored_manifest
                        elif stored_manifest.get("migration") == "institution_cse_ece_ise_v2":
                            if "before" not in stored_manifest:
                                manifest["prior_attempts"] = stored_manifest.get("attempts", [])
                                manifest["prior_attempts"].append({
                                    "status": stored_manifest.get("status"),
                                    "failure_details": stored_manifest.get("failure_details"),
                                })
                            elif manifest.get("already_applied"):
                                manifest = stored_manifest
                            elif _preimage_fingerprint(stored_manifest) == _preimage_fingerprint(manifest):
                                # Rebuild the pending plan from live state and current inputs;
                                # retain only execution history/ownership from the old manifest.
                                manifest["phases"] = stored_manifest.get("phases", {})
                                manifest["last_completed_phase"] = stored_manifest.get("last_completed_phase")
                                manifest["schema_created_by_migration"] = stored_manifest.get("schema_created_by_migration", False)
                                manifest["source_observation_constraint_exists"] = bool(manifest["source_observation_constraint_exists"])
                            else:
                                _abort_prewrite(args.manifest, stored_manifest, "Existing manifest pre-image differs from the current database")
                        else:
                            _abort_prewrite(args.manifest, stored_manifest, "Manifest path contains an unsupported migration")
                    elif manifest.get("already_applied"):
                        _abort_prewrite(args.manifest, None, "Migration is already present but has no pre-image manifest; refusing an unsafe no-op apply")
                    manifest.setdefault("phases", {})
                    manifest["manifest_version"] = 2
                    manifest["status"] = "in_progress"
                    _record_phase(manifest, "preflight_completed")
                    _write_manifest(args.manifest, manifest)

                    def apply_checked(tx: Any) -> None:
                        live_preflight = preflight(tx, args.datasets_root)
                        if not live_preflight.get("ready"):
                            raise MigrationError("Live preflight safety checks failed")
                        if live_preflight.get("already_applied"):
                            return
                        if live_preflight.get("inputs") != manifest.get("inputs"):
                            raise MigrationError("Migration inputs changed after preflight; rerun preflight")
                        if _preimage_fingerprint(live_preflight) != _preimage_fingerprint(manifest):
                            raise MigrationError("Database state changed after preflight; rerun preflight")
                        _apply_tx(tx, manifest)

                    _run_apply_phases(
                        session, manifest, args.manifest, apply_checked,
                        lambda tx: verify_state(tx, manifest),
                    )
                    print("Migration applied and verified.")
                elif args.verify:
                    manifest = _read_manifest(args.manifest)
                    result = session.execute_read(lambda tx: verify_state(tx, manifest))
                    print(json.dumps({k: v for k, v in result.items() if k != "preflight"}, indent=2))
                elif args.rollback:
                    manifest = _read_manifest(args.manifest)
                    data_was_committed = bool(
                        manifest.get("data_transaction_committed")
                        or manifest.get("phases", {}).get("data_transaction_committed", {}).get("outcome") == "completed"
                    )
                    if data_was_committed:
                        session.execute_write(lambda tx: rollback_tx(tx, manifest))
                    else:
                        live = session.execute_read(lambda tx: preflight(tx, Path(manifest.get("dataset_root", str(args.datasets_root)))))
                        if live.get("already_applied"):
                            session.execute_write(lambda tx: rollback_tx(tx, manifest))
                        elif live.get("institution_report", {}).get("existing_matches") or live.get("cse_migration_applied"):
                            raise MigrationError("Graph appears partially modified; refusing broad rollback without a verified pre-image")
                    _remove_migration_constraint(session, manifest, args.manifest)
                    _record_phase(manifest, "rollback_completed")
                    manifest["status"] = "rolled_back"
                    _write_manifest(args.manifest, manifest)
                    print("Recorded migration changes rolled back.")
                else:
                    try:
                        manifest = session.execute_read(lambda tx: preflight(tx, args.datasets_root))
                    except Exception as exc:
                        preflight_exit_code = 2
                        print(json.dumps({
                            "preflight": "blocked_safety_checks_failed",
                            "ready": False,
                            "blockers": [str(exc)],
                        }, indent=2))
                        manifest = None
                    if manifest is None:
                        pass
                    else:
                        if not manifest["ready"]:
                            preflight_exit_code = 2
                        print(json.dumps({
                        "preflight": "ready" if manifest["ready"] else "blocked_safety_checks_failed",
                        "readiness_checks": manifest["readiness_checks"],
                        "institution_id": INSTITUTION_ID,
                        "institution": manifest["institution_report"],
                        "institution_department_relationship_ids": DEPARTMENT_RELATIONSHIP_IDS,
                        "existing_cse_affiliations": len(manifest["before"]["affiliations"]),
                        "observation_ids": manifest["observation_ids"],
                        "source_observation_constraint_exists": manifest["source_observation_constraint_exists"],
                        "datasets_root": manifest["dataset_root"],
                        "departments": manifest["department_report"],
                        "provenance_gaps": {
                            code: report["provenance_gaps"]
                            for code, report in manifest["department_report"].items()
                        },
                        }, indent=2))
        finally:
            driver.close()
        return preflight_exit_code
    except Exception as exc:
        print(f"Migration {('apply' if args.apply else 'verify' if args.verify else 'rollback' if args.rollback else 'preflight')} failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
