"""Content-hash helpers used to verify the integrity of the saved HTML snapshot
and to cross-check it against the content_hash fields recorded in the derived data.
"""
from __future__ import annotations

import hashlib
from pathlib import Path


def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    """Return the lowercase hex sha256 digest of a file's bytes."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def filename_hash_segment(path: Path) -> str | None:
    """Extract the hex hash segment from a filename like
    ``3607b50f...234a9.html`` -> ``3607b50f...234a9``. Returns None if the
    stem doesn't look like a 64-character hex sha256 digest.
    """
    stem = path.stem
    if len(stem) == 64 and all(c in "0123456789abcdef" for c in stem.lower()):
        return stem.lower()
    return None


class HashIntegrityError(Exception):
    """Raised when a snapshot's recomputed hash doesn't match its filename or
    the content_hash fields recorded against it. This is a hard failure: the
    pipeline refuses to normalize data whose source snapshot can't be trusted.
    """


def verify_snapshot_integrity(html_path: Path, expected_hashes: set[str]) -> str:
    """Recompute the sha256 of ``html_path`` and verify it matches both the
    hash embedded in the filename (if present) and every distinct
    content_hash value seen in the derived records that claim to cite it.

    Returns the verified hash. Raises HashIntegrityError on any mismatch.
    """
    actual = sha256_file(html_path)

    name_hash = filename_hash_segment(html_path)
    if name_hash is not None and name_hash != actual:
        raise HashIntegrityError(
            f"Snapshot filename hash segment {name_hash!r} does not match "
            f"recomputed sha256 {actual!r} for {html_path}"
        )

    mismatched = {h for h in expected_hashes if h and h != actual}
    if mismatched:
        raise HashIntegrityError(
            f"{len(mismatched)} content_hash value(s) referenced by derived records "
            f"do not match the recomputed sha256 {actual!r} of {html_path}: "
            f"{sorted(mismatched)[:5]}"
        )

    return actual
