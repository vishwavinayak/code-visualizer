"""Shared fixtures."""

from __future__ import annotations

import json
from pathlib import Path

import pytest


@pytest.fixture
def output_dir(tmp_path: Path) -> Path:
    """A fresh directory for generated files."""
    d = tmp_path / "output"
    d.mkdir()
    return d


def trace_payload(html: str) -> dict:
    """Extract the embedded TRACE_DATA JSON from an exported page."""
    return json.loads(html.split("const TRACE_DATA = ", 1)[1].split(";\nconst $", 1)[0])
