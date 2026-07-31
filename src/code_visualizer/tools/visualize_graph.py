"""MCP Tool: Visualize graphs as Excalidraw diagrams."""

from __future__ import annotations

from typing import Any, Optional

from code_visualizer.primitives.elements import make_ellipse, make_text, make_arrow, make_line
from code_visualizer.primitives.colors import get_color
from code_visualizer.primitives.styles import (
    NODE_STYLE, HIGHLIGHT_STYLE, TITLE_STYLE,
)
from code_visualizer.layout.graph_layout import layout_graph
from code_visualizer.renderer import render_to_file, get_output_path


def visualize_graph_diagram(
    title: str,
    nodes: list[str],
    edges: list[dict[str, Any]],
    directed: bool = True,
    highlights: dict[str, str] | None = None,
    highlighted_edges: set[tuple[str, str]] | None = None,
    annotations: list[str] | None = None,
    step_number: int | None = None,
    output_dir: str | None = None,
) -> dict[str, Any]:
    """Generate an Excalidraw graph diagram with circular layout."""
    elements = []
    highlights = highlights or {}
    highlighted_edges = set(highlighted_edges or [])
    annotations = annotations or []

    # Title
    elements.append(make_text(x=100, y=30, text=title, color="#e0e0e0", **TITLE_STYLE))

    # Compute layout
    graph_layout = layout_graph(nodes, edges, x=400, y=300, radius=150)

    # Edges first (behind nodes)
    for edge_data in graph_layout["edges"]:
        from_cx = edge_data["from_cx"]
        from_cy = edge_data["from_cy"]
        to_cx = edge_data["to_cx"]
        to_cy = edge_data["to_cy"]

        # Check if edge is highlighted
        is_hl = False
        for orig_edge in edges:
            if (orig_edge["from"], orig_edge["to"]) == (edge_data.get("from_label"), edge_data.get("to_label")):
                if (orig_edge["from"], orig_edge["to"]) in highlighted_edges:
                    is_hl = True
                    break

        stroke = "#ec407a" if is_hl else "#666666"

        if directed:
            elements.extend(make_arrow(
                start_x=from_cx, start_y=from_cy,
                end_x=to_cx, end_y=to_cy,
                stroke=stroke, end_arrowhead="arrow",
                strokeWidth=1, roughness=0, opacity=70,
            ))
        else:
            elements.append(make_line(
                points_list=[[0, 0], [to_cx - from_cx, to_cy - from_cy]],
                x=from_cx, y=from_cy,
                stroke=stroke, strokeWidth=1, roughness=0, opacity=70,
            ))

        # Weight label
        weight = edge_data.get("weight")
        if weight is not None:
            elements.append(make_text(
                x=edge_data["label_x"], y=edge_data["label_y"],
                text=str(weight), font_size=14, font_family=3, color="#e0e0e0",
            ))

    # Nodes
    for node_data in graph_layout["nodes"]:
        label = node_data["label"]
        r = node_data["radius"]

        if label in highlights:
            color = get_color(highlights[label])
            style = {**HIGHLIGHT_STYLE}
        else:
            color = get_color("default")
            style = {**NODE_STYLE}

        elements.extend(make_ellipse(
            x=node_data["cx"] - r, y=node_data["cy"] - r,
            width=r * 2, height=r * 2,
            fill=color["fill"], stroke=color["stroke"],
            label=label, **style,
        ))

    # Annotations
    ann_y = 300 + graph_layout["total_height"] / 2 + 30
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
        "message": f"✅ Graph diagram saved to {abs_path}",
    }
