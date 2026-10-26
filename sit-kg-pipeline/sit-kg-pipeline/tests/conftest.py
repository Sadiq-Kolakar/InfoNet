from __future__ import annotations

import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))


@pytest.fixture(scope="session")
def project_root() -> Path:
    return PROJECT_ROOT


@pytest.fixture(scope="session")
def real_bundle_zip(project_root: Path) -> Path:
    path = project_root / "data" / "00_input" / "sit-kg-scraper-recovery-bundle.zip"
    assert path.exists(), f"expected bundled input at {path}"
    return path
