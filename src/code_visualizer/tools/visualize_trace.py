"""MCP Tool: Visualize multi-step algorithm traces as interactive HTML.

The primary visualization tool — combines multiple data structures
in a single interactive step-by-step HTML/SVG player.

Supports: array, linkedlist, tree, graph, stack, queue, hashmap,
matrix, heap, trie, priority_queue, set.
"""

from __future__ import annotations

from typing import Any

from code_visualizer.html_renderer import render_trace_to_html, get_html_output_path


def visualize_trace_diagram(
    title: str,
    steps: list[dict[str, Any]],
    output_dir: str | None = None,
) -> dict[str, Any]:
    """Generate a multi-step algorithm trace as a single interactive HTML player.

    Args:
        title: Diagram title.
        steps: List of step dicts.
        output_dir: Optional output directory override.
    """
    safe_title = title.lower().replace(" ", "_").replace("—", "_").replace("-", "_")
    safe_title = "".join(c for c in safe_title if c.isalnum() or c == "_")
    filename = f"{safe_title}_trace"

    html_path = render_trace_to_html(
        title=title,
        steps=steps,
        filepath=get_html_output_path(filename, output_dir),
    )
    return {
        "filepath": str(html_path),
        "step_count": len(steps),
        "output_format": "html",
        "message": f"✅ Interactive HTML trace ({len(steps)} steps) saved to {html_path}",
    }
