"""MCP Tool: Visualize linked lists as interactive HTML diagrams."""

from __future__ import annotations

from typing import Any

from code_visualizer.html_renderer import render_trace_to_html, get_html_output_path


def visualize_linkedlist_diagram(
    title: str,
    nodes: list[Any],
    pointers: dict[str, int] | None = None,
    highlights: dict[int, str] | None = None,
    connections: list[tuple[int, int]] | None = None,
    annotations: list[str] | None = None,
    step_number: int | None = None,
    output_dir: str | None = None,
) -> dict[str, Any]:
    """Generate an interactive HTML linked list diagram."""
    highlights_str = {str(k): v for k, v in (highlights or {}).items()}
    description = " | ".join(annotations) if annotations else title

    steps = [{
        "step_number": step_number if step_number is not None else 1,
        "description": description,
        "data_structures": [{
            "type": "linkedlist",
            "data": nodes,
            "pointers": pointers or {},
            "highlights": highlights_str,
            "connections": [list(c) for c in (connections or [])],
            "label": "LinkedList",
        }],
    }]

    safe_title = title.lower().replace(" ", "_").replace("—", "_").replace("-", "_")
    safe_title = "".join(c for c in safe_title if c.isalnum() or c == "_")
    filename = f"{safe_title}_step_{step_number}" if step_number is not None else f"{safe_title}_linkedlist"
    abs_path = render_trace_to_html(
        title=title,
        steps=steps,
        filepath=get_html_output_path(filename, output_dir),
    )
    return {
        "filepath": str(abs_path),
        "step_count": 1,
        "output_format": "html",
        "message": f"✅ LinkedList HTML visualization saved to {abs_path}",
    }
