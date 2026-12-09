from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import migrate_first_institution as migration


def test_fixed_crosswalk_ids_are_persisted():
    crosswalk = json.loads((migration.BACKEND / "config/migration_crosswalk.json").read_text())
    migration_crosswalk = crosswalk["first_institution_migration"]
    assert migration_crosswalk["institution_id"] == "INST-000001"
    assert migration_crosswalk["institution_department_relationship_id"] == "REL-000001"
    assert migration_crosswalk["department_id"] == "DEPT-9d979a8ef1d6"
    assert migration_crosswalk["department_relationship_ids"] == {
        "CSE": "REL-000001", "ECE": "REL-000002", "ISE": "REL-000003",
    }
    assert migration_crosswalk["normalized_dataset_root"].endswith("out/02_normalized")


def test_canonical_relationship_catalogue_and_exclusive_entity_labels():
    from infonet_common.catalogue import ENTITY_TYPES, RELATIONSHIP_DIRECTIONS, RELATIONSHIP_TYPES

    assert RELATIONSHIP_DIRECTIONS["OFFERS_SPECIALIZATION"] == ("Department", "Specialization")
    assert RELATIONSHIP_DIRECTIONS["SPECIALIZES_IN"] == ("Person", "Specialization")
    assert "OFFERS_SPECIALIZATION" in RELATIONSHIP_TYPES
    assert "HAS_SPECIALIZATION" not in RELATIONSHIP_TYPES
    assert "Facility" in ENTITY_TYPES
    assert migration._has_exact_entity_type_label(["InfonetManaged", "Entity", "Facility"], "Facility")
    assert not migration._has_exact_entity_type_label(
        ["InfonetManaged", "Entity", "Facility", "Laboratory"], "Facility"
    )


def test_loader_rejects_unsupported_entity_types_including_unapproved_facility_alias(tmp_path):
    root = tmp_path / "normalized"
    _write_shared_entities(root, {
        "departments": [{"id": "DEPT-ECE", "department_code": "ECE", "name": "ECE"}],
        "other": [{"id": "ECE-OTHER", "type": "ResearchCenter", "department_code": "ECE", "department_id": "DEPT-ECE", "name": "Center"}],
    })
    _write_shared_relationships(root, {"unused": []})
    with pytest.raises(migration.MigrationError, match="unsupported or unknown normalized type"):
        migration.load_department_datasets(root)


@pytest.mark.parametrize("url", [
    "https://sit.ac.in/path",
    "https://SIT.AC.IN./path",
])
def test_official_source_accepts_exact_hostname(url):
    assert migration.official_source_url(url)


@pytest.mark.parametrize("url", [
    "https://sit.ac.in.attacker.example/path",
    "https://attacker-sit.ac.in/path",
    "https://sub.sit.ac.in/path",
    "http://sit.ac.in/path",
    "https://user@sit.ac.in/path",
])
def test_official_source_rejects_deceptive_hosts_and_urls(url):
    assert not migration.official_source_url(url)


def test_observation_payload_nested_values_are_deterministic_and_lossless():
    source = {
        "id": "PROG-CONFLICT-001",
        "conflicting_fields": {"duration": ["2 years", "3 years"]},
        "program_name": "B.E. CSE",
    }
    props = migration._expected_observation("ProgramConflict", source)
    assert json.loads(props["source_payload_json"]) == source
    assert json.loads(props["conflicting_fields_json"]) == source["conflicting_fields"]
    assert props["program_name"] == source["program_name"]


def test_existing_observation_records_are_loaded_without_new_ids():
    loaded = migration.load_observations()
    assert {record["id"] for record in loaded["ProgramConflict"]} == {"PROG-CONFLICT-001"}
    assert {record["id"] for record in loaded["HodClaim"]} == {"DERIVED-HOD-CLAIM-1807df530108"}
    conflict = loaded["ProgramConflict"][0]
    hod_claim = loaded["HodClaim"][0]
    assert conflict["resolution_status"] == "unresolved_preserved_both"
    assert hod_claim["claim_status"] == "source_claim_needs_independent_verification"
    assert hod_claim["claim_promoted_to_relationship"] is False
    assert json.loads(migration._expected_observation("HodClaim", hod_claim)["source_payload_json"]) == hod_claim


def _write_jsonl(path: Path, records: list[dict]):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(record) + "\n" for record in records), encoding="utf-8")


def _write_shared_entities(root: Path, records_by_file: dict[str, list[dict]]):
    for name, records in records_by_file.items():
        _write_jsonl(root / "entities" / f"{name}.jsonl", records)


def _write_shared_relationships(root: Path, records_by_file: dict[str, list[dict]]):
    for name, records in records_by_file.items():
        _write_jsonl(root / "relationships" / f"{name}.jsonl", records)


def test_department_dataset_counts_specializations_facilities_and_provenance_gaps(tmp_path):
    root = tmp_path / "normalized"
    _write_shared_entities(root, {
        "departments": [
            {"id": "DEPT-ECE", "department_code": "ECE", "name": "ECE"},
            {"id": "DEPT-ISE", "department_code": "ISE", "name": "ISE"},
        ],
        "programs": [{"id": "ECE-PROG", "entity_type": "program", "department_code": "ECE", "department_id": "DEPT-ECE", "name": "B.E. ECE"}],
        "specializations": [{"id": "ECE-SPEC", "department_code": "ECE", "department_id": "DEPT-ECE", "name": "VLSI"}],
        "facilities": [{"id": "ECE-FAC", "entity_type": "facility", "department_code": "ECE", "department_id": "DEPT-ECE", "name": "Microwave Lab"}],
        "people": [{"id": "ECE-PERSON", "department_code": "ECE", "department_id": "DEPT-ECE", "name": "ECE Faculty"},
                   {"id": "ISE-PERSON", "department_code": "ISE", "department_id": "DEPT-ISE", "name": "Faculty Name"}],
    })
    _write_shared_relationships(root, {
        "ownership": [],
    })
    _write_jsonl(root / "relationships" / "department_has_facility.jsonl", [
        {"id": "ECE-REL-1", "relationship_type": "HAS_FACILITY", "department_id": "DEPT-ECE", "facility_id": "ECE-FAC"},
    ])
    _write_jsonl(root / "relationships" / "person_specializes_in.jsonl", [
        {"id": "ECE-REL-2", "relationship_type": "SPECIALIZES_IN", "person_id": "ECE-PERSON", "specialization_id": "ECE-SPEC"},
    ])
    _write_jsonl(root / "relationships" / "person_affiliated_with_department.jsonl", [
        {"id": "ISE-REL-1", "relationship_type": "AFFILIATED_WITH", "person_id": "ISE-PERSON", "department_id": "DEPT-ISE"},
    ])

    datasets = migration.load_department_datasets(root)
    assert datasets["ECE"]["department_id"] == "DEPT-ECE"
    assert migration._counts_by_type(datasets["ECE"]["entities"]) == {
        "Department": 1, "Program": 1, "Specialization": 1, "Facility": 1, "Person": 1,
    }
    assert migration._counts_by_relationship(datasets["ECE"]["relationships"]) == {
        "SPECIALIZES_IN": 1, "HAS_FACILITY": 1, "OFFERS_SPECIALIZATION": 1,
    }
    ownership = next(rel for rel in datasets["ECE"]["relationships"] if rel["relationship_type"] == "OFFERS_SPECIALIZATION")
    assert ownership["target_id"] == "ECE-SPEC"
    assert ownership["id"] == "REL-DEPT-SPECIALIZATION-ECE-SPEC"
    assert ownership["derivation_method"] == "explicit_normalized_department_id"
    assert "source_url" not in ownership
    ise_gaps = datasets["ISE"]["provenance_gaps"]
    assert any(gap["id"] == "ISE-PERSON" and "source_url" in gap["missing_fields"] for gap in ise_gaps)
    ise_person = next(entity for entity in datasets["ISE"]["entities"] if entity["id"] == "ISE-PERSON")
    assert "source_url" not in ise_person and "verification_status" not in ise_person


def test_existing_offers_specialization_edge_prevents_derived_duplicate(tmp_path):
    root = tmp_path / "normalized"
    _write_shared_entities(root, {
        "departments": [{"id": "DEPT-ISE", "department_code": "ISE", "name": "ISE"}],
        "specializations": [{"id": "ISE-SPEC-1", "department_code": "ISE", "department_id": "DEPT-ISE", "name": "Networks"}],
    })
    _write_shared_relationships(root, {
        "department_offers_specialization": [{
            "id": "ISE-OWNERSHIP-1", "relationship_type": "OFFERS_SPECIALIZATION",
            "department_id": "DEPT-ISE", "specialization_id": "ISE-SPEC-1",
        }],
    })
    dataset = migration.load_department_datasets(root)["ISE"]
    ownership = [r for r in dataset["relationships"] if r["relationship_type"] == "OFFERS_SPECIALIZATION"]
    assert len(ownership) == 1
    assert ownership[0]["id"] == "ISE-OWNERSHIP-1"
    assert not dataset["derived_relationships"]


def test_source_observation_references_are_type_checked():
    datasets = {
        code: {"entities": [], "relationships": []} for code in migration.SUPPORTED_DEPARTMENTS
    }
    datasets["CSE"]["entities"] = [
        {"id": migration.DEPARTMENT_ID, "type": "Department"},
        {"id": "PROGRAM-1", "type": "Program"},
        {"id": "PERSON-1", "type": "Person"},
    ]
    valid = {
        "ProgramConflict": [{"id": "PC-1", "conflicting_entity_ids": ["PROGRAM-1"]}],
        "HodClaim": [{"id": "HC-1", "department_id": migration.DEPARTMENT_ID}],
    }
    migration._validate_observation_references(valid, datasets)
    invalid = {**valid, "ProgramConflict": [{"id": "PC-2", "conflicting_entity_ids": ["PERSON-1"]}]}
    with pytest.raises(migration.MigrationError, match="non-Program"):
        migration._validate_observation_references(invalid, datasets)


def test_apply_creates_department_nodes_before_links_and_keeps_facility_specialization_provenance(monkeypatch):
    manifest = manifest_with_affiliations()
    ece_department = {"id": "DEPT-ECE", "type": "Department", "name": "ECE", "source_reference": "PDF-2"}
    facility = {"id": "ECE-FAC", "type": "Facility", "name": "Microwave Lab", "source_reference": "PDF-2"}
    specialization = {"id": "ECE-SPEC", "type": "Specialization", "name": "VLSI"}
    program = {"id": "ECE-PROG", "type": "Program", "name": "B.E. ECE"}
    person = {"id": "ECE-PERSON", "type": "Person", "name": "Faculty"}
    rel_facility = {"id": "ECE-R1", "relationship_type": "HAS_FACILITY", "source_id": "DEPT-ECE", "target_id": "ECE-FAC", "source_reference": "PDF-2"}
    rel_owns_specialization = {"id": "ECE-R2", "relationship_type": "OFFERS_SPECIALIZATION", "source_id": "DEPT-ECE", "target_id": "ECE-SPEC"}
    rel_specializes = {"id": "ECE-R3", "relationship_type": "SPECIALIZES_IN", "source_id": "ECE-PERSON", "target_id": "ECE-SPEC"}
    manifest["department_datasets"]["ECE"].update({
        "entities": [ece_department, facility, specialization, program, person],
        "relationships": [rel_facility, rel_owns_specialization, rel_specializes],
    })
    manifest["created_entity_records"] = [ece_department, facility, specialization, program, person]
    manifest["created_relationship_records"] = [rel_facility, rel_owns_specialization, rel_specializes]
    manifest["created_department_links"].append({
        "department_code": "ECE", "department_id": "DEPT-ECE", "relationship_id": migration.DEPARTMENT_RELATIONSHIP_IDS["ECE"],
    })
    monkeypatch.setattr(migration, "load_observations", lambda: {})

    tx = RecordingTx()
    migration._apply_tx(tx, manifest)
    queries = [query for query, _ in tx.calls]
    department_create_index = next(index for index, query in enumerate(queries) if "CREATE (n:InfonetManaged:Entity:Department" in query)
    institution_link_index = next(index for index, query in enumerate(queries) if "INSTITUTION_HAS_DEPARTMENT" in query)
    relationship_create_indexes = [index for index, query in enumerate(queries) if "CREATE (a)-[r:" in query]
    assert department_create_index < institution_link_index < min(relationship_create_indexes)
    created_facility = next(parameters["props"] for query, parameters in tx.calls if "Entity:Facility" in query)
    assert created_facility["source_reference"] == "PDF-2"
    assert json.loads(created_facility["normalized_payload_json"]) == facility
    assert {query.split("[r:", 1)[1].split(" ", 1)[0] for query in queries if "CREATE (a)-[r:" in query} == {
        "HAS_FACILITY", "OFFERS_SPECIALIZATION", "SPECIALIZES_IN",
    }


def test_duplicate_ids_across_ece_ise_are_rejected_but_equal_names_are_not_merged(tmp_path):
    root = tmp_path / "institutional"
    _write_shared_entities(root, {
        "departments": [
            {"id": "DEPT-ECE", "department_code": "ECE", "name": "Electronics"},
            {"id": "DEPT-ISE", "department_code": "ISE", "name": "Information Science"},
        ],
        "people": [
            {"id": "ECE-PERSON", "department_code": "ECE", "department_id": "DEPT-ECE", "name": "Same Name"},
            {"id": "ISE-PERSON", "department_code": "ISE", "department_id": "DEPT-ISE", "name": "Same Name"},
        ],
    })
    _write_shared_relationships(root, {"unused": []})
    datasets = migration.load_department_datasets(root)
    candidates = datasets["ECE"]["name_collision_candidates"]
    assert candidates == [{
        "entity_type": "Person", "normalized_name": "same name",
        "entity_ids": ["ECE-PERSON", "ISE-PERSON"],
        "resolution": "preserve_separately_no_name_only_merge",
    }]
    _write_jsonl(root / "entities" / "people.jsonl", [
        {"id": "ECE-PERSON", "department_code": "ECE", "department_id": "DEPT-ECE", "name": "Same Name"},
        {"id": "ECE-PERSON", "department_code": "ISE", "department_id": "DEPT-ISE", "name": "Same Name"},
    ])
    with pytest.raises(migration.MigrationError, match="Duplicate entity ID"):
        migration.load_department_datasets(root)


def test_preflight_reports_department_additions_matches_and_ise_provenance_gaps(tmp_path, monkeypatch):
    root = tmp_path / "normalized"
    cse = migration.load_department_datasets(migration.DEFAULT_DATASETS_ROOT)["CSE"]
    department_records = {
        "ECE": {
            "entities": [
                {"id": "DEPT-ECE", "type": "Department", "department_code": "ECE", "name": "ECE"},
                {"id": "ECE-FAC", "type": "Facility", "department_code": "ECE", "department_id": "DEPT-ECE", "name": "Microwave Lab"},
                {"id": "ECE-PROG", "type": "Program", "department_code": "ECE", "department_id": "DEPT-ECE", "name": "B.E. ECE"},
                {"id": "ECE-SPEC", "type": "Specialization", "department_code": "ECE", "department_id": "DEPT-ECE", "name": "VLSI"},
                {"id": "ECE-PERSON", "type": "Person", "department_code": "ECE", "department_id": "DEPT-ECE", "name": "Faculty"},
            ],
            "relationships": [
                {"id": "ECE-R1", "relationship_type": "HAS_FACILITY", "department_id": "DEPT-ECE", "facility_id": "ECE-FAC"},
                {"id": "ECE-R2", "relationship_type": "OFFERS_PROGRAM", "department_id": "DEPT-ECE", "program_id": "ECE-PROG"},
                {"id": "ECE-R3", "relationship_type": "OFFERS_SPECIALIZATION", "department_id": "DEPT-ECE", "specialization_id": "ECE-SPEC"},
                {"id": "ECE-R4", "relationship_type": "SPECIALIZES_IN", "person_id": "ECE-PERSON", "specialization_id": "ECE-SPEC"},
            ],
        },
        "ISE": {
            "entities": [
                {"id": "DEPT-ISE", "type": "Department", "department_code": "ISE", "name": "ISE"},
                {"id": "ISE-PERSON", "type": "Person", "department_code": "ISE", "department_id": "DEPT-ISE", "name": "Faculty"},
            ],
            "relationships": [
                {"id": "ISE-R1", "relationship_type": "AFFILIATED_WITH", "person_id": "ISE-PERSON", "department_id": "DEPT-ISE"},
            ],
        },
    }
    entities_by_file = {name: [] for name in ("departments", "people", "laboratories", "facilities", "programs", "specializations")}
    relationships_by_file = {name: [] for name in ("department_has_laboratory", "department_has_facility", "person_affiliated_with_department", "department_offers_program", "person_specializes_in")}
    file_by_type = {"Department": "departments", "Person": "people", "Laboratory": "laboratories", "Facility": "facilities", "Program": "programs", "Specialization": "specializations"}
    for entity in cse["entities"]:
        entities_by_file[file_by_type[entity["type"]]].append(entity)
    for relationship in cse["relationships"]:
        source_file = {
            "HAS_LABORATORY": "department_has_laboratory", "HAS_FACILITY": "department_has_facility",
            "AFFILIATED_WITH": "person_affiliated_with_department", "OFFERS_PROGRAM": "department_offers_program",
            "SPECIALIZES_IN": "person_specializes_in",
        }[relationship["relationship_type"]]
        relationships_by_file[source_file].append(relationship)
    for data in department_records.values():
        for entity in data["entities"]:
            entities_by_file[file_by_type[entity["type"]]].append(entity)
        for relationship in data["relationships"]:
            source_file = {
                "HAS_LABORATORY": "department_has_laboratory", "HAS_FACILITY": "department_has_facility",
                "AFFILIATED_WITH": "person_affiliated_with_department", "OFFERS_PROGRAM": "department_offers_program",
                "SPECIALIZES_IN": "person_specializes_in", "OFFERS_SPECIALIZATION": "department_owns_specialization",
            }[relationship["relationship_type"]]
            relationships_by_file.setdefault(source_file, []).append(relationship)
    _write_shared_entities(root, entities_by_file)
    _write_shared_relationships(root, relationships_by_file)

    monkeypatch.setattr(migration, "load_observations", lambda: {
        "ProgramConflict": [{"id": "OBS-PC", "program_name": "B.E. CSE"}],
        "HodClaim": [{"id": "OBS-HOD", "person_id": "P-1"}],
    })
    monkeypatch.setattr(migration, "_constraint_state", lambda tx: ([
        {"name": "entity_id", "entityType": "NODE", "labelsOrTypes": ["Entity"], "properties": ["id"], "type": "NODE_PROPERTY_UNIQUENESS"}
    ], [{"entityType": "NODE", "labelsOrTypes": ["Entity"], "properties": ["id"], "state": "ONLINE"}]))
    affiliations = [
        {"source_id": f"P-{i}", "target_id": migration.DEPARTMENT_ID, "props": {
            "id": f"AFF-{i}", "source_url": "https://sit.ac.in/cse", "confidence_status": "legacy",
        }} for i in range(59)
    ]
    state = {
        "department": {"id": migration.DEPARTMENT_ID}, "affiliations": affiliations,
        "affiliation_id_matches": [
            {"id": row["props"]["id"], "type": "AFFILIATED_WITH", "source_id": row["source_id"], "target_id": row["target_id"], "props": row["props"]}
            for row in affiliations
        ],
        "cse_graph_metrics": {"entities": 81, "relationships": 81},
        "institutions": [], "institution_edges": [], "department_institution_edges": [],
        "observations": [], "all_source_observation_ids": {"total": 0, "with_id": 0, "ids": []},
        "id_matches": [
            {"id": entity["id"], "labels": ["InfonetManaged", "Entity", entity["type"]], "props": migration._entity_props(entity)}
            for entity in cse["entities"]
        ],
        "relationship_id_matches": [
            {"id": rel["id"], "type": rel["relationship_type"], "source_id": rel["source_id"], "target_id": rel["target_id"], "props": migration._relationship_props(rel)}
            for rel in cse["relationships"]
        ],
        "hod_relationships": [expected_hod_row()],
    }
    monkeypatch.setattr(migration, "_state_query", lambda *args: state)

    result = migration.preflight(object(), root)
    assert result["datasets_ready"] is True, result["readiness_checks"]
    assert result["ready"] is True
    assert all(result["readiness_checks"].values())
    assert result["execution_plan"]["filesystem_manifest_is_atomic_with_neo4j"] is False
    assert result["department_report"]["ECE"]["expected_additions"]["entities"] == 5
    assert result["department_report"]["ECE"]["expected_additions"]["relationships_by_type"] == {
        "HAS_FACILITY": 1, "OFFERS_PROGRAM": 1, "OFFERS_SPECIALIZATION": 1, "SPECIALIZES_IN": 1,
    }
    assert result["department_report"]["ISE"]["expected_additions"]["entities"] == 2
    assert result["department_report"]["ISE"]["provenance_gaps"]["count"] > 0
    assert result["department_report"]["ISE"]["provenance_gaps"]["records"]
    assert result["department_report"]["CSE"]["expected_additions"]["entities"] == 0

    existing_bundles = migration.load_department_datasets(root)
    state["id_matches"] = [
        {"id": entity["id"], "labels": ["InfonetManaged", "Entity", entity["type"]], "props": migration._entity_props(entity)}
        for code in ("CSE", "ECE", "ISE") for entity in existing_bundles[code]["entities"]
    ]
    state["relationship_id_matches"] = [
        {"id": relationship["id"], "type": relationship["relationship_type"],
         "source_id": relationship["source_id"], "target_id": relationship["target_id"],
         "props": migration._relationship_props(relationship)}
        for code in ("CSE", "ECE", "ISE") for relationship in existing_bundles[code]["relationships"]
    ]
    rerun = migration.preflight(object(), root)
    assert rerun["department_report"]["ECE"]["expected_additions"]["entities"] == 0
    assert rerun["department_report"]["ECE"]["expected_additions"]["normalized_relationships"] == 0
    assert rerun["department_report"]["ECE"]["existing_matches"]["entities"] == 5
    assert rerun["department_report"]["ECE"]["existing_matches"]["relationships"] == 4

    ece_department_match = next(row for row in state["id_matches"] if row["id"] == "DEPT-ECE")
    ece_department_match["props"]["name"] = "Conflicting existing name"
    conflicted = migration.preflight(object(), root)
    assert conflicted["datasets_ready"] is False
    assert conflicted["department_report"]["ECE"]["status"] == "conflict"
    assert any("Entity ID" in message and "different type or property" in message
               for message in conflicted["department_report"]["ECE"]["conflicts"])


def test_preflight_marks_missing_datasets_without_claiming_zero_database_matches():
    datasets = migration.load_department_datasets(Path("a-path-that-does-not-exist"))
    for code in ("ECE", "ISE"):
        assert datasets[code]["status"] == "missing_data"
        assert datasets[code]["department_id"] is None


def test_loader_reads_the_archive_shared_layout_without_extracting(tmp_path):
    normalized = tmp_path / "normalized"
    _write_shared_entities(normalized, {"departments": [
        {"id": migration.DEPARTMENT_ID, "department_code": "CSE", "name": "CSE"},
        {"id": "DEPT-ece-sit", "department_code": "ECE", "name": "ECE"},
        {"id": "DEPT-ise-sit", "department_code": "ISE", "name": "ISE"},
    ]})
    _write_shared_relationships(normalized, {"person_affiliated_with_department": []})
    archive_path = tmp_path / "sit-kg-pipeline.zip"
    with zipfile.ZipFile(archive_path, "w") as archive:
        for source in normalized.rglob("*.jsonl"):
            archive.write(source, f"sit-kg-pipeline/out/02_normalized/{source.relative_to(normalized).as_posix()}")

    loaded = migration.load_department_datasets(archive_path)
    assert [loaded[code]["department_id"] for code in ("CSE", "ECE", "ISE")] == [
        migration.DEPARTMENT_ID, "DEPT-ece-sit", "DEPT-ise-sit",
    ]
    assert all(loaded[code]["status"] == "ready" for code in ("CSE", "ECE", "ISE"))
    assert not (tmp_path / "out").exists()


def test_shared_loader_rejects_duplicate_relationship_ids_and_missing_endpoints(tmp_path):
    root = tmp_path / "normalized"
    _write_shared_entities(root, {
        "departments": [
            {"id": "DEPT-ece-sit", "department_code": "ECE", "name": "ECE"},
            {"id": "DEPT-ise-sit", "department_code": "ISE", "name": "ISE"},
        ],
        "people": [
            {"id": "ECE-PERSON", "department_code": "ECE", "department_id": "DEPT-ece-sit", "name": "ECE Person"},
            {"id": "ISE-PERSON", "department_code": "ISE", "department_id": "DEPT-ise-sit", "name": "ISE Person"},
        ],
    })
    _write_shared_relationships(root, {"person_affiliated_with_department": [
        {"id": "DUP-REL", "relationship_type": "AFFILIATED_WITH", "person_id": "ECE-PERSON", "department_id": "DEPT-ece-sit"},
        {"id": "DUP-REL", "relationship_type": "AFFILIATED_WITH", "person_id": "ISE-PERSON", "department_id": "DEPT-ise-sit"},
    ]})
    with pytest.raises(migration.MigrationError, match="Duplicate relationship ID"):
        migration.load_department_datasets(root)

    _write_jsonl(root / "relationships" / "person_affiliated_with_department.jsonl", [
        {"id": "MISSING-ENDPOINT", "relationship_type": "AFFILIATED_WITH", "person_id": "NO-SUCH-PERSON", "department_id": "DEPT-ece-sit"},
    ])
    with pytest.raises(migration.MigrationError, match="missing normalized endpoint"):
        migration.load_department_datasets(root)


class RecordingTx:
    def __init__(self, fail_on_affiliation: str | None = None):
        self.calls: list[tuple[str, dict]] = []
        self.fail_on_affiliation = fail_on_affiliation

    def run(self, query, parameters):
        self.calls.append((query, parameters))
        if "RETURN count(r) AS updated" in query:
            if parameters["id"] == self.fail_on_affiliation:
                raise RuntimeError("simulated transaction failure")
            return Result([{"updated": 1}])
        if "RETURN count(r) AS restored" in query:
            return Result([{"restored": 1}])
        if "RETURN count(r) AS deleted" in query:
            return Result([{"deleted": 1}])
        if "RETURN count(i) AS created" in query or "RETURN count(n) AS created" in query or "RETURN count(r) AS created" in query:
            return Result([{"created": 1}])
        if "RETURN count(r) AS count" in query:
            return Result([{"count": 1}])
        if "RETURN count(i) AS deleted" in query:
            return Result([{"deleted": 1}])
        return ConsumedResult([])


class Result:
    def __init__(self, records):
        self.records = records

    def data(self):
        return self.records


def manifest_with_affiliations(count=59, *, applied=False):
    rows = []
    for index in range(count):
        props = {
            "id": f"AFF-{index:03d}",
            "source_url": "https://sit.ac.in/cse",
            "confidence_status": "inferred_from_cse_department_page_needs_review",
        }
        if applied:
            props.update({
                "source_acceptance_status": "accepted_official_source",
                "confidence_status": "inferred_from_source_context",
                "review_status": "not_required",
                "legacy_confidence_status": "inferred_from_cse_department_page_needs_review",
            })
        rows.append({"source_id": f"P-{index}", "target_id": migration.DEPARTMENT_ID, "props": props})
    return {
        "migration": "institution_cse_ece_ise_v2",
        "datasets_ready": True,
        "dataset_root": str(migration.DEFAULT_DATASETS_ROOT),
        "department_datasets": {"ECE": {"status": "ready", "entities": [], "relationships": [], "department_id": "DEPT-ECE"}, "ISE": {"status": "ready", "entities": [], "relationships": [], "department_id": "DEPT-ISE"}},
        "created_entity_records": [],
        "created_relationship_records": [],
        "created_department_links": ([] if applied else [
            {"department_code": code, "department_id": dept_id, "relationship_id": migration.DEPARTMENT_RELATIONSHIP_IDS[code]}
            for code, dept_id in (("CSE", migration.DEPARTMENT_ID), ("ECE", "DEPT-ECE"), ("ISE", "DEPT-ISE"))
        ]),
        "created_observation_ids": [],
        "source_observation_constraint_exists": True,
        "observation_ids": [],
        "source_observations": {},
        "before": {
            "institutions": ([{"props": {"id": migration.INSTITUTION_ID, "name": "Siddaganga Institute of Technology"}, "labels": ["Entity", "Institution"]}] if applied else []),
            "institution_edges": ([{"id": migration.INSTITUTION_REL_ID}] if applied else []),
        "department_institution_edges": ([
            {"source_id": migration.INSTITUTION_ID, "target_id": dept_id, "props": {"id": migration.DEPARTMENT_RELATIONSHIP_IDS[code]}}
            for code, dept_id in (("CSE", migration.DEPARTMENT_ID), ("ECE", "DEPT-ECE"), ("ISE", "DEPT-ISE"))
        ] if applied else []),
            "affiliations": rows,
            "observations": [],
            "hod_relationships": [{"source_id": "PERSON", "target_id": migration.DEPARTMENT_ID, "props": {"confirmation_source": "user_confirmed", "confirmed_on": "2026-10-26"}}],
        },
    }


def expected_hod_row():
    override = migration._hod_override()
    return {"source_id": override["source_id"], "target_id": override["target_id"], "props": {
        "status": override["status"], "confirmation_source": override["confirmation_source"],
        "confirmed_on": override["confirmed_on"],
    }}


def test_apply_updates_exactly_59_existing_relationships_and_preserves_legacy_confidence(monkeypatch):
    monkeypatch.setattr(migration, "load_observations", lambda: {})
    tx = RecordingTx()
    migration._apply_tx(tx, manifest_with_affiliations())
    updates = [(query, params) for query, params in tx.calls if "RETURN count(r) AS updated" in query]
    assert len(updates) == 59
    assert {params["old_confidence"] for _, params in updates} == {"inferred_from_cse_department_page_needs_review"}
    assert {params["id"] for _, params in updates} == {f"AFF-{i:03d}" for i in range(59)}
    assert all(params["source_id"] == f"P-{index}" for index, (_, params) in enumerate(updates))
    assert all(params["department_id"] == migration.DEPARTMENT_ID for _, params in updates)
    assert all("r.legacy_confidence_status = $old_confidence" in query for query, _ in updates)
    assert all("independent_source_verified" not in query for query, _ in updates)


def test_applied_manifest_rerun_does_not_rewrite_existing_edges(monkeypatch):
    monkeypatch.setattr(migration, "load_observations", lambda: {})
    tx = RecordingTx()
    migration._apply_tx(tx, manifest_with_affiliations(applied=True))
    assert not any("RETURN count(r) AS updated" in query for query, _ in tx.calls)
    assert not any("CREATE (i:" in query or "INSTITUTION_HAS_DEPARTMENT {id:" in query for query, _ in tx.calls)


def test_apply_failure_propagates_for_transaction_rollback():
    tx = RecordingTx(fail_on_affiliation="AFF-017")
    with pytest.raises(RuntimeError, match="simulated transaction failure"):
        migration._apply_tx(tx, manifest_with_affiliations())


class SchemaSession:
    def __init__(self, constraints=None):
        self.constraints = list(constraints or [])
        self.schema_queries = []
        self.write_calls = 0
        self.read_calls = 0

    def execute_read(self, callback):
        self.read_calls += 1
        return callback(self)

    def execute_write(self, callback):
        self.write_calls += 1
        return callback(self)

    def run(self, query, parameters=None):
        self.schema_queries.append(query)
        if query.startswith("SHOW CONSTRAINTS"):
            return Result(self.constraints)
        if query.startswith("SHOW INDEXES"):
            return Result([])
        if query.startswith("CREATE CONSTRAINT"):
            self.constraints = [{
                "name": migration.CONSTRAINT_NAME,
                "type": "UNIQUENESS",
                "entityType": "NODE",
                "labelsOrTypes": ["SourceObservation"],
                "properties": ["id"],
            }]
        if query.startswith("DROP CONSTRAINT"):
            self.constraints = []
        return ConsumedResult([])


class ConsumedResult(Result):
    def consume(self):
        return None


def test_schema_and_data_transactions_are_separate_and_existing_constraint_is_reused(tmp_path):
    session = SchemaSession([{
        "name": migration.CONSTRAINT_NAME,
        "type": "UNIQUENESS",
        "entityType": "NODE",
        "labelsOrTypes": ["SourceObservation"],
        "properties": ["id"],
    }])
    manifest = {"phases": {}, "schema_created_by_migration": False}
    path = tmp_path / "manifest.json"
    migration._ensure_observation_constraint(session, manifest, path)
    assert not any(query.startswith("CREATE CONSTRAINT") for query in session.schema_queries)
    assert manifest["phases"]["schema_already_present"]["outcome"] == "completed"
    assert not manifest["schema_created_by_migration"]

    tx = RecordingTx()
    migration._apply_tx(tx, manifest_with_affiliations())
    assert not any("CONSTRAINT" in query for query, _ in tx.calls)


def test_data_failure_after_schema_creation_is_recorded_without_cleanup(tmp_path):
    session = SchemaSession()
    manifest = {"phases": {}, "schema_created_by_migration": False, "data_transaction_committed": False}
    path = tmp_path / "manifest.json"

    def fail_data(_tx):
        raise RuntimeError("write failed")

    with pytest.raises(RuntimeError, match="write failed"):
        migration._run_apply_phases(session, manifest, path, fail_data, lambda _tx: None)
    assert any(query.startswith("CREATE CONSTRAINT") for query in session.schema_queries)
    assert not any(query.startswith("DROP CONSTRAINT") for query in session.schema_queries)
    assert manifest["status"] == "migration_failed"
    assert manifest["schema_created_by_migration"] is True
    assert manifest["data_transaction_committed"] is False
    assert manifest["failure_details"]["database_modified"] is True


def test_schema_rollback_is_separate_and_only_removes_owned_constraint(tmp_path):
    constraint = {
        "name": migration.CONSTRAINT_NAME,
        "type": "UNIQUENESS",
        "entityType": "NODE",
        "labelsOrTypes": ["SourceObservation"],
        "properties": ["id"],
    }
    session = SchemaSession([constraint])
    manifest = {"schema_created_by_migration": False, "phases": {}}
    path = tmp_path / "manifest.json"
    migration._remove_migration_constraint(session, manifest, path)
    assert not any(query.startswith("DROP CONSTRAINT") for query in session.schema_queries)

    manifest["schema_created_by_migration"] = True
    migration._remove_migration_constraint(session, manifest, path)
    assert sum(query.startswith("DROP CONSTRAINT") for query in session.schema_queries) == 1
    assert manifest["phases"]["schema_removed_after_rollback"]["outcome"] == "completed"


def test_verification_failure_records_committed_state_and_retry_rechecks_live_schema(tmp_path):
    session = SchemaSession()
    manifest = {"phases": {}, "schema_created_by_migration": False, "data_transaction_committed": False}
    path = tmp_path / "manifest.json"
    writes = []
    with pytest.raises(RuntimeError, match="verification failed"):
        migration._run_apply_phases(
            session, manifest, path, lambda _tx: writes.append("committed"),
            lambda _tx: (_ for _ in ()).throw(RuntimeError("verification failed")),
        )
    assert manifest["data_transaction_committed"] is True
    assert manifest["phases"]["data_transaction_committed"]["outcome"] == "completed"
    assert manifest["failure_details"]["last_completed_phase"] == "data_transaction_committed"

    # Retry sees the existing constraint and reruns verification against live state.
    migration._run_apply_phases(
        session, manifest, path, lambda _tx: writes.append("retry inspected"), lambda _tx: {"ok": True},
    )
    assert writes == ["committed", "retry inspected"]
    assert sum(query.startswith("CREATE CONSTRAINT") for query in session.schema_queries) == 1
    assert manifest["status"] == "migration_completed"


def test_rollback_uses_narrow_ids_without_detach_delete(monkeypatch):
    manifest = manifest_with_affiliations()
    current_affiliations = []
    for row in manifest["before"]["affiliations"]:
        item = {**row, "props": dict(row["props"])}
        item["props"].update({
            "source_acceptance_status": "accepted_official_source",
            "confidence_status": "inferred_from_source_context",
            "review_status": "not_required",
            "legacy_confidence_status": row["props"]["confidence_status"],
        })
        current_affiliations.append(item)
    state = {
        "hod_relationships": manifest["before"]["hod_relationships"],
        "affiliations": current_affiliations,
        "institutions": [{"props": {"id": migration.INSTITUTION_ID, "name": "Siddaganga Institute of Technology"}, "labels": ["Entity", "Institution"]}],
        "institution_edges": [{"id": migration.INSTITUTION_REL_ID}],
        "department_institution_edges": [
            {"source_id": migration.INSTITUTION_ID, "target_id": dept_id, "props": {"id": migration.DEPARTMENT_RELATIONSHIP_IDS[code]}}
            for code, dept_id in (("CSE", migration.DEPARTMENT_ID), ("ECE", "DEPT-ECE"), ("ISE", "DEPT-ISE"))
        ],
        "observations": [],
    }
    monkeypatch.setattr(migration, "_state_query", lambda *args: state)
    monkeypatch.setattr(migration, "load_observations", lambda: {})
    tx = RecordingTx()
    migration.rollback_tx(tx, manifest)
    all_queries = "\n".join(query for query, _ in tx.calls)
    assert "DETACH DELETE" not in all_queries
    assert "AFFILIATED_WITH {id: $id}" in all_queries
    assert "INSTITUTION_HAS_DEPARTMENT {id: $relationship_id}" in all_queries


def test_rollback_refuses_changed_hod_relationship(monkeypatch):
    manifest = manifest_with_affiliations()
    state = {
        "hod_relationships": [], "affiliations": manifest["before"]["affiliations"],
        "institutions": [{"props": {"id": migration.INSTITUTION_ID, "name": "Siddaganga Institute of Technology"}, "labels": ["Entity", "Institution"]}],
        "institution_edges": [{"id": migration.INSTITUTION_REL_ID}], "observations": [],
    }
    monkeypatch.setattr(migration, "_state_query", lambda *args: state)
    tx = RecordingTx()
    with pytest.raises(migration.MigrationError, match="HOD relationship changed"):
        migration.rollback_tx(tx, manifest)
    assert not tx.calls


def test_preflight_fails_closed_on_id_collision(monkeypatch):
    observations = {"ProgramConflict": [{"id": "OBS-1"}], "HodClaim": [{"id": "OBS-2"}]}
    monkeypatch.setattr(migration, "load_observations", lambda: observations)
    monkeypatch.setattr(migration, "_constraint_state", lambda tx: ([
        {"entityType": "NODE", "labelsOrTypes": ["Entity"], "properties": ["id"], "type": "NODE_PROPERTY_UNIQUENESS"}
    ], [{"entityType": "NODE", "labelsOrTypes": ["Entity"], "properties": ["id"], "state": "ONLINE"}]))
    affiliations = [
        {"source_id": f"P-{i}", "target_id": migration.DEPARTMENT_ID, "props": {
            "id": f"AFF-{i}", "source_url": "https://sit.ac.in/cse", "confidence_status": "legacy"
        }} for i in range(59)
    ]
    affiliation_id_matches = [
        {"id": row["props"]["id"], "type": "AFFILIATED_WITH", "source_id": row["source_id"],
         "target_id": row["target_id"], "props": row["props"]}
        for row in affiliations
    ]
    monkeypatch.setattr(migration, "_state_query", lambda *args: {
        "department": {"id": migration.DEPARTMENT_ID}, "affiliations": affiliations,
        "institutions": [], "institution_edges": [], "observations": [],
        "id_matches": [{"id": "OBS-1", "labels": ["Entity", "Person"], "props": {"id": "OBS-1"}}],
        "relationship_id_matches": [], "affiliation_id_matches": affiliation_id_matches, "hod_relationships": [expected_hod_row()],
        "all_source_observation_ids": {"total": 0, "with_id": 0, "ids": []},
        "department_institution_edges": [], "cse_graph_metrics": {"entities": 81, "relationships": 81},
    })
    with pytest.raises(migration.MigrationError, match="ID collision"):
        migration.preflight(object())


def test_preflight_requires_exactly_59_affiliations(monkeypatch):
    observations = {"ProgramConflict": [{"id": "OBS-1"}], "HodClaim": [{"id": "OBS-2"}]}
    monkeypatch.setattr(migration, "load_observations", lambda: observations)
    monkeypatch.setattr(migration, "_constraint_state", lambda tx: ([
        {"entityType": "NODE", "labelsOrTypes": ["Entity"], "properties": ["id"], "type": "NODE_PROPERTY_UNIQUENESS"}
    ], [{"entityType": "NODE", "labelsOrTypes": ["Entity"], "properties": ["id"], "state": "ONLINE"}]))
    monkeypatch.setattr(migration, "_state_query", lambda *args: {
        "department": {"id": migration.DEPARTMENT_ID}, "affiliations": [],
        "institutions": [], "institution_edges": [], "observations": [],
        "id_matches": [], "relationship_id_matches": [], "hod_relationships": [expected_hod_row()],
        "all_source_observation_ids": {"total": 0, "with_id": 0, "ids": []},
        "department_institution_edges": [], "cse_graph_metrics": {"entities": 81, "relationships": 81},
    })
    with pytest.raises(migration.MigrationError, match="exactly 59"):
        migration.preflight(object())
