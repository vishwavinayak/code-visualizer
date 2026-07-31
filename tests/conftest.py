"""Shared test fixtures and configuration."""

import shutil
import tempfile

import pytest


@pytest.fixture
def output_dir(tmp_path):
    """Provide a temporary output directory that is cleaned up after each test."""
    d = tmp_path / "output"
    d.mkdir()
    return str(d)
