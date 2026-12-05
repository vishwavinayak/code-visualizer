"""MCP Tool: Visualize arrays and hashmaps as interactive HTML diagrams."""

from __future__ import annotations

from typing import Any

from code_visualizer.html_renderer import get_html_output_path, render_trace_to_html, safe_filename



def visualize_array_diagram(
    title: str,
    array: list[Any],
    highlights: dict[int, str] | None = None,
    pointers: dict[str, int] | None = None,
    annotations: list[str] | None = None,
    step_number: int | None = None,
    output_dir: str | None = None,
) -> dict[str, Any]:
    """Generate an interactive HTML array diagram."""
    highlights = {str(k): v for k, v in (highlights or {}).items()}
    description = " | ".join(annotations) if annotations else title

    steps = [{
        "step_number": step_number if step_number is not None else 1,
        "description": description,
        "data_structures": [{
            "type": "array",
            "data": array,
            "highlights": highlights,
            "pointers": pointers or {},
            "label": "Array",
        }],
    }]

    filename = safe_filename(title, "array", step_number)
    abs_path = render_trace_to_html(
        title=title,
        steps=steps,
        filepath=get_html_output_path(filename, output_dir),
    )
    return {
        "filepath": str(abs_path),
        "step_count": 1,
        "output_format": "html",
        "message": f"✅ Array HTML visualization saved to {abs_path}",
    }


def visualize_hashmap_diagram(
    title: str,
    hashmap: dict[str, Any],
    highlights: dict[str, str] | None = None,
    annotations: list[str] | None = None,
    step_number: int | None = None,
    output_dir: str | None = None,
) -> dict[str, Any]:
    """Generate an interactive HTML hashmap diagram."""
    description = " | ".join(annotations) if annotations else title

    steps = [{
        "step_number": step_number if step_number is not None else 1,
        "description": description,
        "data_structures": [{
            "type": "hashmap",
            "data": hashmap,
            "highlights": highlights or {},
            "label": "HashMap",
        }],
    }]

    filename = safe_filename(title, "hashmap", step_number)
    abs_path = render_trace_to_html(
        title=title,
        steps=steps,
        filepath=get_html_output_path(filename, output_dir),
    )
    return {
        "filepath": str(abs_path),
        "step_count": 1,
        "output_format": "html",
        "message": f"✅ HashMap HTML visualization saved to {abs_path}",
    }
