"""Read the existing project relationship overrides without writing to Neo4j."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any


@lru_cache(maxsize=1)
def _configured_overrides() -> dict[tuple[str, str, str], dict[str, Any]]:
    config_path = Path(__file__).resolve().parents[2] / "config" / "relationship_overrides.json"
    try:
        records = json.loads(config_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return {
        (record["type"], record["source_id"], record["target_id"]): record
        for record in records
        if all(record.get(key) for key in ("type", "source_id", "target_id"))
    }


def preserve_configured_override(
    relationship_type: str,
    source_id: str,
    target_id: str,
    properties: dict[str, Any],
) -> dict[str, Any]:
    """Fill only absent relationship properties from the matching saved override."""
    result = dict(properties)
    override = _configured_overrides().get((relationship_type, source_id, target_id))
    if override is None or override.get("confirmation_source") != "user_confirmed":
        return result
    for key in (
        "id", "status", "confirmation_source", "confirmed_on",
        "independent_source_verified",
    ):
        if result.get(key) is None and key in override:
            result[key] = override[key]
    return result
