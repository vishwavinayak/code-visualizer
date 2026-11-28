"""MCP Tool: Visualize binary trees as interactive HTML/SVG diagrams."""

from __future__ import annotations

from typing import Any

from code_visualizer.html_renderer import render_trace_to_html, get_html_output_path


def visualize_tree_diagram(
    title: str,
    tree: dict[str, Any],
    highlights: dict[str, str] | None = None,
    current_node: str | None = None,
    annotations: list[str] | None = None,
    show_values: bool = True,
    step_number: int | None = None,
    output_dir: str | None = None,
) -> dict[str, Any]:
    """Generate an interactive HTML binary tree diagram."""
    description = " | ".join(annotations) if annotations else title

    steps = [{
        "step_number": step_number if step_number is not None else 1,
        "description": description,
        "data_structures": [{
            "type": "tree",
            "data": tree,
            "highlights": highlights or {},
            "current_node": current_node,
            "show_values": show_values,
            "label": "Binary Tree",
        }],
    }]

    safe_title = title.lower().replace(" ", "_").replace("—", "_").replace("-", "_")
    safe_title = "".join(c for c in safe_title if c.isalnum() or c == "_")
    filename = f"{safe_title}_step_{step_number}" if step_number is not None else f"{safe_title}_tree"
    abs_path = render_trace_to_html(
        title=title,
        steps=steps,
        filepath=get_html_output_path(filename, output_dir),
    )
    return {
        "filepath": str(abs_path),
        "step_count": 1,
        "output_format": "html",
        "message": f"✅ Tree HTML visualization saved to {abs_path}",
    }
