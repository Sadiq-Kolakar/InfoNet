from __future__ import annotations

import hashlib

import pytest
from sitkg_pipeline.hashing import HashIntegrityError, filename_hash_segment, sha256_file, verify_snapshot_integrity


def test_sha256_file_matches_hashlib(tmp_path):
    p = tmp_path / "sample.txt"
    p.write_bytes(b"hello knowledge graph")
    expected = hashlib.sha256(b"hello knowledge graph").hexdigest()
    assert sha256_file(p) == expected


def test_filename_hash_segment_extracts_valid_hex(tmp_path):
    digest = "a" * 64
    p = tmp_path / f"{digest}.html"
    assert filename_hash_segment(p) == digest


def test_filename_hash_segment_none_for_non_hash_name(tmp_path):
    p = tmp_path / "not_a_hash.html"
    assert filename_hash_segment(p) is None


def test_verify_snapshot_integrity_success(tmp_path):
    content = b"<html>fixture page</html>"
    digest = hashlib.sha256(content).hexdigest()
    p = tmp_path / f"{digest}.html"
    p.write_bytes(content)
    result = verify_snapshot_integrity(p, expected_hashes={digest})
    assert result == digest


def test_verify_snapshot_integrity_detects_filename_mismatch(tmp_path):
    content = b"<html>fixture page</html>"
    actual_digest = hashlib.sha256(content).hexdigest()
    wrong_digest = "b" * 64
    p = tmp_path / f"{wrong_digest}.html"
    p.write_bytes(content)
    with pytest.raises(HashIntegrityError):
        verify_snapshot_integrity(p, expected_hashes={actual_digest})


def test_verify_snapshot_integrity_detects_content_hash_mismatch(tmp_path):
    content = b"<html>fixture page</html>"
    digest = hashlib.sha256(content).hexdigest()
    p = tmp_path / f"{digest}.html"
    p.write_bytes(content)
    with pytest.raises(HashIntegrityError):
        verify_snapshot_integrity(p, expected_hashes={digest, "c" * 64})
