"""MCP Tool: Visualize multi-step algorithm traces.

The most flexible visualization tool — combines multiple data structures
in a single diagram, showing the algorithm's execution flow step by step.

Supports: array, linkedlist, tree, graph, stack, queue, hashmap,
matrix, heap, trie, priority_queue, set.
"""

from __future__ import annotations

import logging
from typing import Any

from code_visualizer.primitives.elements import (
    make_rectangle,
    make_ellipse,
    make_text,
    make_arrow,
)
from code_visualizer.primitives.colors import get_color, get_step_color
from code_visualizer.primitives.styles import (
    CELL_STYLE,
    NODE_STYLE,
    HIGHLIGHT_STYLE,
    TITLE_STYLE,
    INDEX_STYLE,
    POINTER_STYLE,
)
from code_visualizer.layout.linear import (
    layout_array,
    layout_pointers,
    layout_hashmap,
    layout_stack_queue,
    layout_matrix,
)
from code_visualizer.layout.tree_layout import layout_binary_tree
from code_visualizer.layout.graph_layout import layout_graph
from code_visualizer.renderer import render_to_file, get_output_path

logger = logging.getLogger(__name__)

# Layout constants
STEP_WIDTH = 900
STEP_HEIGHT_BASE = 280
STEP_PADDING = 40
STEP_GAP = 50
DS_GAP = 30


def _parse_highlights(highlights: dict | None) -> dict[int, str]:
    """Convert string keys to int keys for index-based highlights."""
    if not highlights:
        return {}
    result = {}
    for k, v in highlights.items():
        try:
            result[int(k)] = v
        except (ValueError, TypeError):
            result[k] = v
    return result


# ─── Per-data-structure renderers ─────────────────────────────────


def _render_array_ds(ds, offset_x, offset_y):
    elements = []
    values = ds.get("data", [])
    highlights = _parse_highlights(ds.get("highlights", {}))
    pointers = ds.get("pointers", {})
    ds_label = ds.get("label", "")

    if ds_label:
        elements.append(make_text(
            x=offset_x, y=offset_y - 22,
            text=ds_label, font_size=14, font_family=3, color="#888888",
        ))

    layout = layout_array(values, x=offset_x, y=offset_y)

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

    for idx_info in layout["indices"]:
        elements.append(make_text(
            x=idx_info["x"], y=idx_info["y"],
            text=idx_info["text"], color="#666666", **INDEX_STYLE,
        ))

    width = layout["total_width"]
    height = layout["total_height"]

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
        height += 50

    return elements, width, height


def _render_hashmap_ds(ds, offset_x, offset_y):
    elements = []
    data = ds.get("data", {})
    highlights = ds.get("highlights", {})
    ds_label = ds.get("label", "HashMap")

    hm_layout = layout_hashmap(data, x=offset_x, y=offset_y)

    elements.append(make_text(
        x=hm_layout["title"]["x"], y=hm_layout["title"]["y"],
        text=ds_label, font_size=14, font_family=3, color="#888888",
    ))

    for entry in hm_layout["entries"]:
        key_str = str(entry["key"])
        if key_str in highlights:
            color = get_color(highlights[key_str])
            style = {**HIGHLIGHT_STYLE}
        else:
            color = get_color("default")
            style = {**CELL_STYLE}
        label_text = f"{entry['key']}: {entry['value']}"
        elements.extend(make_rectangle(
            x=entry["x"], y=entry["y"],
            width=entry["width"], height=entry["height"],
            fill=color["fill"], stroke=color["stroke"],
            label=label_text, **style,
        ))

    return elements, hm_layout["total_width"], hm_layout["total_height"]


def _render_stack_queue_ds(ds, offset_x, offset_y):
    elements = []
    values = ds.get("data", [])
    kind = ds.get("type", "stack")
    highlights = _parse_highlights(ds.get("highlights", {}))
    ds_label = ds.get("label", kind.capitalize())

    elements.append(make_text(
        x=offset_x, y=offset_y - 22,
        text=ds_label, font_size=14, font_family=3, color="#888888",
    ))

    sq_layout = layout_stack_queue(values, x=offset_x, y=offset_y, kind=kind)

    for cell in sq_layout["cells"]:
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

    for label_name, label_pos in sq_layout.get("labels", {}).items():
        elements.append(make_text(
            x=label_pos["x"], y=label_pos["y"],
            text=label_name.upper(), font_size=12, font_family=3, color="#888888",
        ))

    return elements, sq_layout["total_width"], sq_layout["total_height"]


def _render_matrix_ds(ds, offset_x, offset_y):
    elements = []
    data_2d = ds.get("data", [[]])
    highlights = _parse_highlights(ds.get("highlights", {}))
    ds_label = ds.get("label", "Matrix")

    elements.append(make_text(
        x=offset_x, y=offset_y - 22,
        text=ds_label, font_size=14, font_family=3, color="#888888",
    ))

    mat_layout = layout_matrix(data_2d, x=offset_x + 25, y=offset_y + 25, cell_width=50, cell_height=40)

    for cell in mat_layout["cells"]:
        cell_key = f"{cell['row']},{cell['col']}"
        if cell_key in highlights:
            color = get_color(highlights[cell_key])
            style = {**HIGHLIGHT_STYLE}
        elif cell["row"] in highlights:
            color = get_color(highlights[cell["row"]])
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

    for rl in mat_layout.get("row_labels", []):
        elements.append(make_text(x=rl["x"], y=rl["y"], text=rl["text"],
                                  font_size=12, font_family=3, color="#666666"))
    for cl in mat_layout.get("col_labels", []):
        elements.append(make_text(x=cl["x"], y=cl["y"], text=cl["text"],
                                  font_size=12, font_family=3, color="#666666"))

    return elements, mat_layout["total_width"] + 25, mat_layout["total_height"] + 25


def _render_tree_ds(ds, offset_x, offset_y):
    elements = []
    tree_dict = ds.get("data", {})
    highlights = ds.get("highlights", {})
    current_node = ds.get("current_node")
    ds_label = ds.get("label", "")

    if ds_label:
        elements.append(make_text(
            x=offset_x, y=offset_y - 22,
            text=ds_label, font_size=14, font_family=3, color="#888888",
        ))

    tree_layout = layout_binary_tree(tree_dict, x=offset_x + 150, y=offset_y, node_radius=22)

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
        elements.extend(make_ellipse(
            x=node["cx"] - r, y=node["cy"] - r,
            width=r * 2, height=r * 2,
            fill=color["fill"], stroke=color["stroke"],
            label=val_str, **style,
        ))

    for edge in tree_layout["edges"]:
        elements.extend(make_arrow(
            start_x=edge["from_cx"], start_y=edge["from_cy"] + 22,
            end_x=edge["to_cx"], end_y=edge["to_cy"] - 22,
            stroke="#666666", end_arrowhead="arrow",
            strokeWidth=1, roughness=0, opacity=60,
        ))

    return elements, tree_layout["total_width"], tree_layout["total_height"]


def _render_heap_ds(ds, offset_x, offset_y):
    elements = []
    values = ds.get("data", [])
    highlights = _parse_highlights(ds.get("highlights", {}))
    ds_label = ds.get("label", "Heap")

    elements.append(make_text(
        x=offset_x, y=offset_y - 22,
        text=ds_label, font_size=14, font_family=3, color="#888888",
    ))

    if not values:
        return elements, 100, 50

    def list_to_tree(idx):
        if idx >= len(values):
            return None
        return {"val": values[idx], "left": list_to_tree(2 * idx + 1), "right": list_to_tree(2 * idx + 2)}

    tree_ds = {
        "data": list_to_tree(0),
        "highlights": {str(values[k]): v for k, v in highlights.items() if isinstance(k, int) and k < len(values)},
    }
    tree_elems, tree_w, tree_h = _render_tree_ds(tree_ds, offset_x, offset_y)
    elements.extend(tree_elems)

    arr_y = offset_y + tree_h + 20
    arr_ds = {"data": values, "highlights": ds.get("highlights", {}), "label": "Array repr"}
    arr_elems, arr_w, arr_h = _render_array_ds(arr_ds, offset_x, arr_y)
    elements.extend(arr_elems)

    return elements, max(tree_w, arr_w), tree_h + arr_h + 20


def _render_set_ds(ds, offset_x, offset_y):
    elements = []
    values = ds.get("data", [])
    highlights = _parse_highlights(ds.get("highlights", {}))
    ds_label = ds.get("label", "Set")

    elements.append(make_text(
        x=offset_x, y=offset_y - 22,
        text=f"{{ {ds_label} }}", font_size=14, font_family=3, color="#888888",
    ))

    layout = layout_array(values, x=offset_x, y=offset_y, cell_width=50, cell_height=40, gap=6)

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
            label=str(cell["value"]), corner_radius=20, **style,
        ))

    return elements, layout["total_width"], layout["total_height"]


def _render_trie_ds(ds, offset_x, offset_y):
    elements = []
    trie_dict = ds.get("data", {})
    ds_label = ds.get("label", "Trie")

    elements.append(make_text(
        x=offset_x, y=offset_y - 22,
        text=ds_label, font_size=14, font_family=3, color="#888888",
    ))

    try:
        from code_visualizer.layout.tree_layout import layout_trie
        trie_layout = layout_trie(trie_dict, x=offset_x + 150, y=offset_y)

        for node in trie_layout["nodes"]:
            is_end = node.get("is_end", False)
            color = get_color("success" if is_end else "default")
            r = node["radius"]
            elements.extend(make_ellipse(
                x=node["cx"] - r, y=node["cy"] - r,
                width=r * 2, height=r * 2,
                fill=color["fill"], stroke=color["stroke"],
                label=node["char"], **NODE_STYLE,
            ))

        for edge in trie_layout["edges"]:
            elements.extend(make_arrow(
                start_x=edge["from_cx"], start_y=edge["from_cy"] + 20,
                end_x=edge["to_cx"], end_y=edge["to_cy"] - 20,
                stroke="#666666", end_arrowhead="arrow",
                label=edge.get("label", ""),
                strokeWidth=1, roughness=0, opacity=70,
            ))

        return elements, trie_layout["total_width"], trie_layout["total_height"]
    except (ImportError, AttributeError):
        return elements, 200, 50


def _render_graph_ds(ds, offset_x, offset_y):
    elements = []
    nodes_list = ds.get("nodes", [])
    edges_list = ds.get("edges", [])
    highlights = ds.get("highlights", {})
    ds_label = ds.get("label", "Graph")

    if ds_label:
        elements.append(make_text(
            x=offset_x, y=offset_y - 22,
            text=ds_label, font_size=14, font_family=3, color="#888888",
        ))

    graph_layout = layout_graph(nodes_list, edges_list, x=offset_x + 150, y=offset_y + 150, radius=100)

    for node in graph_layout["nodes"]:
        label = node["label"]
        if label in highlights:
            color = get_color(highlights[label])
            style = {**HIGHLIGHT_STYLE}
        else:
            color = get_color("default")
            style = {**NODE_STYLE}
        r = node["radius"]
        elements.extend(make_ellipse(
            x=node["cx"] - r, y=node["cy"] - r,
            width=r * 2, height=r * 2,
            fill=color["fill"], stroke=color["stroke"],
            label=label, **style,
        ))

    for edge in graph_layout["edges"]:
        elements.extend(make_arrow(
            start_x=edge["from_cx"], start_y=edge["from_cy"],
            end_x=edge["to_cx"], end_y=edge["to_cy"],
            stroke="#666666", end_arrowhead="arrow",
            strokeWidth=1, roughness=0, opacity=70,
        ))

    return elements, graph_layout["total_width"], graph_layout["total_height"]


# ─── Dispatcher ───────────────────────────────────────────────────
_DS_RENDERERS = {
    "array": _render_array_ds,
    "hashmap": _render_hashmap_ds,
    "dict": _render_hashmap_ds,
    "stack": _render_stack_queue_ds,
    "queue": _render_stack_queue_ds,
    "matrix": _render_matrix_ds,
    "tree": _render_tree_ds,
    "heap": _render_heap_ds,
    "priority_queue": _render_heap_ds,
    "set": _render_set_ds,
    "trie": _render_trie_ds,
    "graph": _render_graph_ds,
}


def visualize_trace_diagram(
    title: str,
    steps: list[dict[str, Any]],
    layout_direction: str = "vertical",
    output_dir: str | None = None,
) -> dict[str, Any]:
    """Generate a multi-step algorithm trace as a SINGLE Excalidraw diagram."""
    elements: list[dict[str, Any]] = []
    canvas_x, canvas_y = 60, 60

    # Main title
    elements.append(make_text(
        x=canvas_x, y=canvas_y, text=title, color="#e0e0e0", **TITLE_STYLE
    ))

    step_offset_x = canvas_x
    step_offset_y = canvas_y + 60
    actual_step_heights: list[float] = []

    for step in steps:
        step_num = step.get("step_number", 0)
        description = step.get("description", "")
        data_structures = step.get("data_structures", [])
        step_color = get_step_color(step_num)

        elements.append(make_text(
            x=step_offset_x + STEP_PADDING, y=step_offset_y + 8,
            text=f"Step {step_num}", font_size=20, font_family=1, color=step_color["stroke"],
        ))

        if description:
            elements.append(make_text(
                x=step_offset_x + STEP_PADDING + 90, y=step_offset_y + 12,
                text=description, font_size=14, font_family=2, color="#b0b0b0", text_align="left",
            ))

        ds_x = step_offset_x + STEP_PADDING
        ds_y = step_offset_y + 50
        max_ds_height = 0
        total_ds_width = 0

        for ds in data_structures:
            ds_type = ds.get("type", "array")
            renderer = _DS_RENDERERS.get(ds_type, _render_array_ds)
            ds_elements, ds_width, ds_height = renderer(ds, ds_x, ds_y)
            elements.extend(ds_elements)
            max_ds_height = max(max_ds_height, ds_height)
            ds_x += ds_width + DS_GAP
            total_ds_width = ds_x - (step_offset_x + STEP_PADDING)

        actual_step_height = max(STEP_HEIGHT_BASE, max_ds_height + 90)
        frame_width = max(STEP_WIDTH, total_ds_width + 2 * STEP_PADDING)
        elements.extend(make_rectangle(
            x=step_offset_x, y=step_offset_y,
            width=frame_width, height=actual_step_height,
            fill="transparent", stroke=step_color["stroke"],
            corner_radius=12, strokeWidth=1, strokeStyle="dashed", roughness=0, opacity=25,
        ))

        actual_step_heights.append(actual_step_height)

        if layout_direction == "vertical":
            step_offset_y += actual_step_height + STEP_GAP
        else:
            step_offset_x += frame_width + STEP_GAP

    # Connecting arrows
    if layout_direction == "vertical" and len(steps) > 1:
        arrow_x = canvas_x + STEP_WIDTH / 2
        current_y = canvas_y + 60
        for i in range(len(steps) - 1):
            step_bottom = current_y + actual_step_heights[i]
            next_step_top = step_bottom + STEP_GAP
            elements.extend(make_arrow(
                start_x=arrow_x, start_y=step_bottom + 5,
                end_x=arrow_x, end_y=next_step_top - 5,
                stroke="#444444", end_arrowhead="arrow",
                strokeWidth=1, roughness=0, opacity=40,
            ))
            current_y = next_step_top

    # Save
    safe_title = title.lower().replace(" ", "_").replace("—", "_").replace("-", "_")
    safe_title = "".join(c for c in safe_title if c.isalnum() or c == "_")
    filename = f"{safe_title}_trace"
    filepath = get_output_path(filename, output_dir)
    abs_path = render_to_file(elements, filepath)

    return {
        "filepath": str(abs_path),
        "element_count": len(elements),
        "step_count": len(steps),
        "message": f"✅ Trace diagram ({len(steps)} steps) saved to {abs_path}",
    }
