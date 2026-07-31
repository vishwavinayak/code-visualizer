"""MCP Tool: Visualize binary trees as Excalidraw diagrams."""

from __future__ import annotations

from typing import Any, Optional

from code_visualizer.primitives.elements import make_ellipse, make_text, make_arrow
from code_visualizer.primitives.colors import get_color
from code_visualizer.primitives.styles import (
    NODE_STYLE, HIGHLIGHT_STYLE, TITLE_STYLE,
)
from code_visualizer.layout.tree_layout import layout_binary_tree
from code_visualizer.renderer import render_to_file, get_output_path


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
    """Generate an Excalidraw binary tree diagram."""
    elements = []
    highlights = highlights or {}
    annotations = annotations or []

    # Title
    elements.append(make_text(x=100, y=30, text=title, color="#e0e0e0", **TITLE_STYLE))

    # Compute tree layout
    tree_layout = layout_binary_tree(tree, x=400, y=100, node_radius=25)

    # Nodes
    for node in tree_layout["nodes"]:
        val_str = str(node["val"])
        if val_str == str(current_node):
            color = get_color("current")
            style = {**HIGHLIGHT_STYLE}
        elif val_str in highlights:
            color = get_color(highlights[val_str])
            style = {**NODE_STYLE}
        else:
            color = get_color("default")
            style = {**NODE_STYLE}

        r = node["radius"]
        label = val_str if show_values else ""
        elements.extend(make_ellipse(
            x=node["cx"] - r, y=node["cy"] - r,
            width=r * 2, height=r * 2,
            fill=color["fill"], stroke=color["stroke"],
            label=label, **style,
        ))

    # Edges
    for edge in tree_layout["edges"]:
        elements.extend(make_arrow(
            start_x=edge["from_cx"], start_y=edge["from_cy"] + 25,
            end_x=edge["to_cx"], end_y=edge["to_cy"] - 25,
            stroke="#666666", end_arrowhead="arrow",
            strokeWidth=1, roughness=0, opacity=60,
        ))

    # Null markers
    for marker in tree_layout.get("null_markers", []):
        elements.append(make_text(
            x=marker["cx"] - 5, y=marker["cy"] - 8,
            text="×", font_size=16, color="#555555",
        ))

    # Annotations
    ann_y = 100 + tree_layout["total_height"] + 30
    for i, ann in enumerate(annotations):
        elements.append(make_text(x=100, y=ann_y + i * 25, text=ann, font_size=16, color="#b0b0b0"))

    # Save
    if step_number is not None:
        filename = f"{title.lower().replace(' ', '_')}_step_{step_number}"
    else:
        filename = title.lower().replace(" ", "_")
    filepath = get_output_path(filename, output_dir)
    abs_path = render_to_file(elements, filepath)

    return {
        "filepath": str(abs_path),
        "element_count": len(elements),
        "message": f"✅ Tree diagram saved to {abs_path}",
    }
