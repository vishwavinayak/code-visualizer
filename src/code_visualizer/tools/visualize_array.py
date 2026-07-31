"""MCP Tool: Visualize arrays and hashmaps as Excalidraw diagrams."""

from __future__ import annotations

from typing import Any, Optional

from code_visualizer.primitives.elements import make_rectangle, make_text, make_arrow
from code_visualizer.primitives.colors import get_color
from code_visualizer.primitives.styles import (
    CELL_STYLE, HIGHLIGHT_STYLE, TITLE_STYLE, INDEX_STYLE, POINTER_STYLE,
)
from code_visualizer.layout.linear import layout_array, layout_pointers, layout_hashmap
from code_visualizer.renderer import render_to_file, get_output_path


def visualize_array_diagram(
    title: str,
    array: list[Any],
    highlights: dict[int, str] | None = None,
    pointers: dict[str, int] | None = None,
    annotations: list[str] | None = None,
    step_number: int | None = None,
    output_dir: str | None = None,
) -> dict[str, Any]:
    """Generate an Excalidraw array diagram."""
    elements = []
    highlights = highlights or {}
    pointers = pointers or {}
    annotations = annotations or []

    # Title
    elements.append(make_text(x=100, y=30, text=title, color="#e0e0e0", **TITLE_STYLE))

    # Compute layout
    layout = layout_array(array, x=100, y=120)

    # Cells
    for cell in layout["cells"]:
        idx = cell["index"]
        if idx in highlights:
            color = get_color(highlights[idx])
            style = {**HIGHLIGHT_STYLE}
        else:
            color = get_color("default")
            style = {**CELL_STYLE}

        elements.extend(make_rectangle(
            x=cell["x"], y=cell["y"],
            width=cell["width"], height=cell["height"],
            fill=color["fill"], stroke=color["stroke"],
            label=str(cell["value"]), **style,
        ))

    # Index labels
    for idx_info in layout["indices"]:
        elements.append(make_text(
            x=idx_info["x"], y=idx_info["y"],
            text=idx_info["text"], color="#666666", **INDEX_STYLE,
        ))

    # Pointers
    if pointers:
        ptr_layout = layout_pointers(pointers, layout["cells"])
        ptr_colors = ["pointer_a", "pointer_b", "pointer_c"]
        for i, ptr in enumerate(ptr_layout):
            color = get_color(ptr_colors[i % len(ptr_colors)])
            elements.extend(make_arrow(
                start_x=ptr["x"], start_y=ptr["y"],
                end_x=ptr["target_x"], end_y=ptr["target_y"],
                stroke=color["stroke"], end_arrowhead="arrow", **POINTER_STYLE,
            ))
            elements.append(make_text(
                x=ptr["x"] - 15, y=ptr["y"] + 5,
                text=ptr["name"], font_size=14, font_family=3, color=color["stroke"],
            ))

    # Annotations
    ann_y = layout["cells"][-1]["y"] + layout["cells"][-1]["height"] + 60 if layout["cells"] else 250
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
        "message": f"✅ Array diagram saved to {abs_path}",
    }


def visualize_hashmap_diagram(
    title: str,
    hashmap: dict[str, Any],
    highlights: dict[str, str] | None = None,
    annotations: list[str] | None = None,
    step_number: int | None = None,
    output_dir: str | None = None,
) -> dict[str, Any]:
    """Generate an Excalidraw hashmap diagram."""
    elements = []
    highlights = highlights or {}
    annotations = annotations or []

    elements.append(make_text(x=100, y=30, text=title, color="#e0e0e0", **TITLE_STYLE))

    hm_layout = layout_hashmap(hashmap, x=100, y=120)

    # Title label
    elements.append(make_text(
        x=hm_layout["title"]["x"], y=hm_layout["title"]["y"],
        text="HashMap", font_size=16, font_family=3, color="#888888",
    ))

    for entry in hm_layout["entries"]:
        key_str = str(entry["key"])
        if key_str in highlights:
            color = get_color(highlights[key_str])
            style = {**HIGHLIGHT_STYLE}
        else:
            color = get_color("default")
            style = {**CELL_STYLE}

        label = f"{entry['key']}: {entry['value']}"
        elements.extend(make_rectangle(
            x=entry["x"], y=entry["y"],
            width=entry["width"], height=entry["height"],
            fill=color["fill"], stroke=color["stroke"],
            label=label, **style,
        ))

    ann_y = 120 + hm_layout["total_height"] + 20
    for i, ann in enumerate(annotations):
        elements.append(make_text(x=100, y=ann_y + i * 25, text=ann, font_size=16, color="#b0b0b0"))

    if step_number is not None:
        filename = f"{title.lower().replace(' ', '_')}_step_{step_number}"
    else:
        filename = title.lower().replace(" ", "_")
    filepath = get_output_path(filename, output_dir)
    abs_path = render_to_file(elements, filepath)

    return {
        "filepath": str(abs_path),
        "element_count": len(elements),
        "message": f"✅ Hashmap diagram saved to {abs_path}",
    }
