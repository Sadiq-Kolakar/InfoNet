"""I/O helpers: safe zip extraction, JSONL read/write, and BOM-UTF8 CSV read/write
(matching the convention already used by the recovery bundle's own CSVs).
"""
from __future__ import annotations

import csv
import json
import zipfile
from pathlib import Path
from typing import Any, Iterable, Iterator


def safe_extract_zip(zip_path: Path, dest_dir: Path) -> Path:
    """Extract ``zip_path`` into ``dest_dir``, refusing any member whose
    resolved path would land outside dest_dir (zip-slip guard). Returns
    dest_dir. dest_dir is created if it doesn't exist; it is not cleared.
    """
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest_resolved = dest_dir.resolve()

    with zipfile.ZipFile(zip_path) as zf:
        for member in zf.infolist():
            member_path = (dest_dir / member.filename).resolve()
            if dest_resolved not in member_path.parents and member_path != dest_resolved:
                raise ValueError(
                    f"Refusing to extract zip member outside destination: {member.filename!r}"
                )
        zf.extractall(dest_dir)

    return dest_dir


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    with open(path, "r", encoding="utf-8") as f:
        for line_no, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_no}: invalid JSON: {exc}") from exc
    return records


def write_jsonl(path: Path, records: Iterable[dict[str, Any]]) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for record in records:
            f.write(json.dumps(record, ensure_ascii=False, sort_keys=True))
            f.write("\n")
            count += 1
    return count


def write_csv(path: Path, records: list[dict[str, Any]], fieldnames: list[str]) -> int:
    """Write records as UTF-8-with-BOM CSV (matches the original bundle's
    derived/*.csv convention, which opens cleanly in Excel on Windows).
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="raise")
        writer.writeheader()
        count = 0
        for record in records:
            writer.writerow(record)
            count += 1
    return count


def read_csv(path: Path) -> list[dict[str, str]]:
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def find_file(root: Path, suffix: str) -> Path | None:
    matches = sorted(root.rglob(f"*{suffix}"))
    return matches[0] if matches else None


def find_files(root: Path, suffix: str) -> list[Path]:
    return sorted(root.rglob(f"*{suffix}"))
