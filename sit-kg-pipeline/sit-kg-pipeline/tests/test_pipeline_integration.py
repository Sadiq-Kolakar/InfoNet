from __future__ import annotations

import json

from sitkg_pipeline import pipeline


def test_pipeline_runs_end_to_end_on_real_bundle(real_bundle_zip, tmp_path):
    output_dir = tmp_path / "out"
    result = pipeline.run(real_bundle_zip, output_dir)

    # exact counts, derived from manual inspection of the uploaded bundle
    assert result.counts["departments"] == 1
    assert result.counts["people"] == 59
    assert result.counts["faculty"] == 47
    assert result.counts["support_staff"] == 12
    assert result.counts["laboratories"] == 14
    assert result.counts["programs"] == 7
    assert result.counts["hod_claims"] == 1
    assert result.counts["program_conflicts"] == 1
    assert result.counts["relationship_person_affiliated_with_department"] == 59
    assert result.counts["relationship_department_has_laboratory"] == 14
    assert result.counts["relationship_department_offers_program"] == 7

    assert result.counts["validation_errors"] == 0

    assert (output_dir / "03_reports" / "validation_report.md").exists()
    assert (output_dir / "03_reports" / "run_manifest.json").exists()
    assert (output_dir / "00_input_copy" / real_bundle_zip.name).exists()

    manifest = json.loads((output_dir / "03_reports" / "run_manifest.json").read_text(encoding="utf-8"))
    assert manifest["counts"]["people"] == 59
    assert manifest["verified_snapshot_sha256"] == result.verified_hash


def test_pipeline_is_idempotent(real_bundle_zip, tmp_path):
    out1 = tmp_path / "out1"
    out2 = tmp_path / "out2"
    result1 = pipeline.run(real_bundle_zip, out1)
    result2 = pipeline.run(real_bundle_zip, out2)
    assert result1.counts == result2.counts
    assert result1.verified_hash == result2.verified_hash

    # normalized entity files must be byte-identical across runs (deterministic ids/order)
    for rel_path in [
        "02_normalized/entities/people.jsonl",
        "02_normalized/entities/programs.jsonl",
        "02_normalized/relationships/person_affiliated_with_department.jsonl",
        "02_normalized/source_observations/hod_claims.jsonl",
        "02_normalized/source_observations/program_conflicts.jsonl",
    ]:
        content1 = (out1 / rel_path).read_text(encoding="utf-8")
        content2 = (out2 / rel_path).read_text(encoding="utf-8")
        assert content1 == content2, f"{rel_path} differs between runs"


def test_hod_claim_not_promoted_in_real_output(real_bundle_zip, tmp_path):
    output_dir = tmp_path / "out"
    pipeline.run(real_bundle_zip, output_dir)

    hod_path = output_dir / "02_normalized" / "source_observations" / "hod_claims.jsonl"
    records = [json.loads(l) for l in hod_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    assert len(records) == 1
    assert records[0]["claim_promoted_to_relationship"] is False
    assert records[0]["person_name"] == "Dr. R Sumathi"

    for rel_file in (output_dir / "02_normalized" / "relationships").glob("*.jsonl"):
        for line in rel_file.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            rel = json.loads(line)
            assert rel["relationship_type"] != "HOD_OF"


def test_program_conflict_present_in_real_output(real_bundle_zip, tmp_path):
    output_dir = tmp_path / "out"
    pipeline.run(real_bundle_zip, output_dir)

    conflicts_path = output_dir / "02_normalized" / "source_observations" / "program_conflicts.jsonl"
    records = [json.loads(l) for l in conflicts_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    assert len(records) == 1
    assert "Evening Program" in records[0]["program_name"]
    assert len(records[0]["conflicting_entity_ids"]) == 2

    programs_path = output_dir / "02_normalized" / "entities" / "programs.jsonl"
    programs = [json.loads(l) for l in programs_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    # both conflicting program entities must still exist separately
    evening = [p for p in programs if "Evening Program" in p["name"]]
    assert len(evening) == 2
    assert evening[0]["conflict_group"] == evening[1]["conflict_group"]
    assert evening[0]["conflict_group"] is not None


def test_hash_mismatch_raises_and_writes_no_output(tmp_path, real_bundle_zip):
    import zipfile
    import shutil

    # build a corrupted copy of the bundle: tamper with a derived content_hash
    # field so it no longer matches the real snapshot's sha256.
    work_dir = tmp_path / "corrupt_src"
    with zipfile.ZipFile(real_bundle_zip) as zf:
        zf.extractall(work_dir)

    # find derived/programs.jsonl inside the extracted (possibly nested) tree
    programs_path = next(work_dir.rglob("derived/programs.jsonl"))
    text = programs_path.read_text(encoding="utf-8")
    tampered = text.replace(text.splitlines()[0].split('"content_hash":"')[1].split('"')[0], "f" * 64, 1)
    programs_path.write_text(tampered, encoding="utf-8")

    corrupt_zip = tmp_path / "corrupt_bundle.zip"
    with zipfile.ZipFile(corrupt_zip, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in work_dir.rglob("*"):
            if path.is_file():
                zf.write(path, path.relative_to(work_dir))

    from sitkg_pipeline.hashing import HashIntegrityError

    output_dir = tmp_path / "out_corrupt"
    try:
        pipeline.run(corrupt_zip, output_dir)
        assert False, "expected HashIntegrityError"
    except HashIntegrityError:
        pass

    # pipeline must not leave a normalized output directory behind on hard failure
    assert not (output_dir / "02_normalized").exists()
