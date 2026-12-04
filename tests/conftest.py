"""Test fixtures: make the src layout importable before lighttranslation imports."""

from __future__ import annotations

import shutil
import sys
import uuid
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

@pytest.fixture
def tmp_path():
    """Workspace-local temporary directory.

    The default OS temp directory can be inaccessible in sandboxed CI
    environments, so tests use a fresh project-local folder instead.
    """
    path = ROOT / f".testtmp-{uuid.uuid4().hex}"
    path.mkdir(parents=True)
    try:
        yield path
    finally:
        shutil.rmtree(path, ignore_errors=True)
