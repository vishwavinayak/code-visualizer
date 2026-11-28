"""MCP Tool: Visualize graphs as interactive HTML/SVG diagrams."""

from __future__ import annotations

from typing import Any

from code_visualizer.html_renderer import render_trace_to_html, get_html_output_path


def visualize_graph_diagram(
    title: str,
    nodes: list[str],
    edges: list[dict[str, Any]],
    directed: bool = True,
    highlights: dict[str, str] | None = None,
    highlighted_edges: set[tuple[str, str]] | list[tuple[str, str]] | None = None,
    annotations: list[str] | None = None,
    step_number: int | None = None,
    output_dir: str | None = None,
) -> dict[str, Any]:
    """Generate an interactive HTML graph diagram."""
    description = " | ".join(annotations) if annotations else title

    steps = [{
        "step_number": step_number if step_number is not None else 1,
        "description": description,
        "data_structures": [{
            "type": "graph",
            "nodes": nodes,
            "edges": edges,
            "directed": directed,
            "highlights": highlights or {},
            "highlighted_edges": [list(e) for e in (highlighted_edges or [])],
            "label": "Graph",
        }],
    }]

    safe_title = title.lower().replace(" ", "_").replace("—", "_").replace("-", "_")
    safe_title = "".join(c for c in safe_title if c.isalnum() or c == "_")
    filename = f"{safe_title}_step_{step_number}" if step_number is not None else f"{safe_title}_graph"
    abs_path = render_trace_to_html(
        title=title,
        steps=steps,
        filepath=get_html_output_path(filename, output_dir),
    )
    return {
        "filepath": str(abs_path),
        "step_count": 1,
        "output_format": "html",
        "message": f"✅ Graph HTML visualization saved to {abs_path}",
    }
