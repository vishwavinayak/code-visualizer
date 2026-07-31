"""MCP Tool: Visualize linked lists as Excalidraw diagrams."""

from __future__ import annotations

from typing import Any, Optional

from code_visualizer.primitives.elements import make_rectangle, make_text, make_arrow
from code_visualizer.primitives.colors import get_color, get_step_color
from code_visualizer.primitives.styles import (
    CELL_STYLE, HIGHLIGHT_STYLE, TITLE_STYLE, POINTER_STYLE,
)
from code_visualizer.renderer import render_to_file, get_output_path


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
    """Generate an Excalidraw linked list diagram."""
    elements = []
    pointers = pointers or {}
    highlights = highlights or {}
    connections = connections or []
    annotations = annotations or []

    # Title
    elements.append(make_text(x=100, y=30, text=title, color="#e0e0e0", **TITLE_STYLE))

    # Layout nodes horizontally
    start_x, start_y = 100, 150
    node_w, node_h = 60, 40
    gap = 50
    node_rects = []

    for i, val in enumerate(nodes):
        x = start_x + i * (node_w + gap)
        y = start_y

        if i in highlights:
            color = get_color(highlights[i])
            style = {**HIGHLIGHT_STYLE}
        else:
            color = get_color("default")
            style = {**CELL_STYLE}

        cell_elems = make_rectangle(
            x=x, y=y, width=node_w, height=node_h,
            fill=color["fill"], stroke=color["stroke"],
            label=str(val), **style,
        )
        elements.extend(cell_elems)
        node_rects.append({"x": x, "y": y, "w": node_w, "h": node_h})

        # "next" arrow to the following node
        if i < len(nodes) - 1:
            elements.extend(make_arrow(
                start_x=x + node_w, start_y=y + node_h / 2,
                end_x=x + node_w + gap, end_y=y + node_h / 2,
                stroke="#666666", end_arrowhead="arrow",
                strokeWidth=1, roughness=0,
            ))

    # NULL at end
    if nodes:
        null_x = start_x + len(nodes) * (node_w + gap)
        elements.append(make_text(
            x=null_x, y=start_y + node_h / 2 - 10,
            text="NULL", font_size=14, font_family=3, color="#666666",
        ))

    # Pointers
    ptr_colors = ["pointer_a", "pointer_b", "pointer_c"]
    for i, (name, idx) in enumerate(pointers.items()):
        if 0 <= idx < len(node_rects):
            nr = node_rects[idx]
            color = get_color(ptr_colors[i % len(ptr_colors)])
            arrow_y = nr["y"] + nr["h"] + 40 + (i * 30)
            elements.extend(make_arrow(
                start_x=nr["x"] + nr["w"] / 2,
                start_y=arrow_y,
                end_x=nr["x"] + nr["w"] / 2,
                end_y=nr["y"] + nr["h"],
                stroke=color["stroke"], end_arrowhead="arrow", **POINTER_STYLE,
            ))
            elements.append(make_text(
                x=nr["x"] + nr["w"] / 2 - 15, y=arrow_y + 5,
                text=name, font_size=14, font_family=3, color=color["stroke"],
            ))

    # Extra connections (cycles)
    for from_idx, to_idx in connections:
        if 0 <= from_idx < len(node_rects) and 0 <= to_idx < len(node_rects):
            fr = node_rects[from_idx]
            tr = node_rects[to_idx]
            # Draw curved arrow above
            elements.extend(make_arrow(
                start_x=fr["x"] + fr["w"] / 2, start_y=fr["y"] - 10,
                end_x=tr["x"] + tr["w"] / 2, end_y=tr["y"] - 10,
                stroke="#ec407a", end_arrowhead="arrow",
                strokeWidth=2, roughness=0,
            ))

    # Annotations
    ann_y = start_y + node_h + 80 + len(pointers) * 30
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
        "message": f"✅ Linked list diagram saved to {abs_path}",
    }
