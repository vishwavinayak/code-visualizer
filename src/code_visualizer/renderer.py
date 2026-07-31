"""Excalidraw JSON file renderer.

Assembles element dicts into the official Excalidraw document schema
and writes .excalidraw files to the output directory.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

# Default output directory (project root / output)
_DEFAULT_OUTPUT_DIR = Path(__file__).resolve().parents[2] / "output"


def get_output_path(filename: str, output_dir: str | None = None) -> Path:
    """Resolve the output file path, creating directories as needed."""
    base_dir = Path(output_dir) if output_dir else _DEFAULT_OUTPUT_DIR
    base_dir.mkdir(parents=True, exist_ok=True)
    # Sanitize filename
    safe = filename.replace(" ", "_").replace("/", "_")
    if not safe.endswith(".excalidraw"):
        safe += ".excalidraw"
    return base_dir / safe


def render_to_file(
    elements: list[dict[str, Any]],
    filepath: Path,
    background_color: str = "#1e1e1e",
) -> Path:
    """Write elements to an Excalidraw JSON file.

    Args:
        elements: List of Excalidraw element dicts.
        filepath: Absolute path to write the file.
        background_color: Canvas background color.

    Returns:
        The absolute path to the written file.
    """
    document = {
        "type": "excalidraw",
        "version": 2,
        "source": "https://excalidraw.com",
        "elements": elements,
        "appState": {
            "gridSize": None,
            "viewBackgroundColor": background_color,
        },
        "files": {},
    }

    filepath = Path(filepath)
    filepath.parent.mkdir(parents=True, exist_ok=True)
    filepath.write_text(json.dumps(document, indent=2), encoding="utf-8")

    logger.info("Wrote %d elements to %s", len(elements), filepath)
    return filepath.resolve()
