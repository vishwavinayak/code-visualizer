"""Layout algorithms for linear data structures."""

from typing import List, Dict, Any


def layout_array(
    values: List[Any],
    x: float = 0,
    y: float = 0,
    cell_width: float = 60,
    cell_height: float = 50,
    gap: float = 4,
    direction: str = "horizontal",
) -> Dict[str, Any]:
    """Compute positions for an array visualization."""
    cells = []
    indices = []
    current_x = x
    current_y = y

    for i, val in enumerate(values):
        cells.append(
            {
                "x": current_x,
                "y": current_y,
                "width": cell_width,
                "height": cell_height,
                "value": val,
                "index": i,
            }
        )
        if direction == "horizontal":
            indices.append(
                {
                    "x": current_x + cell_width / 2,
                    "y": current_y + cell_height + 20,
                    "text": str(i),
                    "index": i,
                }
            )
            current_x += cell_width + gap
        else:
            indices.append(
                {
                    "x": current_x - 20,
                    "y": current_y + cell_height / 2,
                    "text": str(i),
                    "index": i,
                }
            )
            current_y += cell_height + gap

    if direction == "horizontal":
        total_width = (cell_width + gap) * len(values) - gap if values else 0
        total_height = cell_height + 40
    else:
        total_height = (cell_height + gap) * len(values) - gap if values else 0
        total_width = cell_width + 40

    return {
        "cells": cells,
        "indices": indices,
        "total_width": float(total_width),
        "total_height": float(total_height),
    }


def layout_matrix(
    values_2d: List[List[Any]],
    x: float = 0,
    y: float = 0,
    cell_width: float = 60,
    cell_height: float = 50,
    gap: float = 4,
) -> Dict[str, Any]:
    """Compute positions for a 2D matrix."""
    cells = []
    row_labels = []
    col_labels = []
    rows = len(values_2d)
    cols = len(values_2d[0]) if rows > 0 else 0

    for r in range(rows):
        row_y = y + r * (cell_height + gap)
        row_labels.append({"x": x - 20, "y": row_y + cell_height / 2, "text": str(r)})
        for c in range(cols):
            col_x = x + c * (cell_width + gap)
            cells.append(
                {
                    "x": col_x,
                    "y": row_y,
                    "width": cell_width,
                    "height": cell_height,
                    "value": values_2d[r][c],
                    "row": r,
                    "col": c,
                }
            )
            if r == 0:
                col_labels.append(
                    {"x": col_x + cell_width / 2, "y": y - 20, "text": str(c)}
                )

    total_width = cols * (cell_width + gap) - gap if cols > 0 else 0
    total_height = rows * (cell_height + gap) - gap if rows > 0 else 0

    return {
        "cells": cells,
        "row_labels": row_labels,
        "col_labels": col_labels,
        "total_width": float(total_width),
        "total_height": float(total_height),
    }


def layout_string(
    chars: str,
    x: float = 0,
    y: float = 0,
    cell_width: float = 40,
    cell_height: float = 50,
    gap: float = 2,
) -> Dict[str, Any]:
    """Compute positions for a string character-by-character visualization."""
    return layout_array(list(chars), x, y, cell_width, cell_height, gap, "horizontal")


def layout_pointers(
    pointer_positions: Dict[str, int],
    cells: List[Dict[str, Any]],
    pointer_y_offset: float = 40,
) -> List[Dict[str, Any]]:
    """Compute positions for pointer arrows pointing at specific array cells."""
    result = []
    index_to_pointers: Dict[int, List[str]] = {}
    for name, idx in pointer_positions.items():
        if idx not in index_to_pointers:
            index_to_pointers[idx] = []
        index_to_pointers[idx].append(name)

    cell_map = {cell["index"]: cell for cell in cells}

    for idx, names in index_to_pointers.items():
        if idx not in cell_map:
            continue
        cell = cell_map[idx]
        target_x = cell["x"] + cell["width"] / 2
        target_y = cell["y"]

        for i, name in enumerate(names):
            y_pos = target_y - pointer_y_offset - (i * 30)
            result.append(
                {
                    "name": name,
                    "x": float(target_x),
                    "y": float(y_pos),
                    "target_x": float(target_x),
                    "target_y": float(target_y),
                }
            )
    return result


def layout_hashmap(
    entries: Dict[str, Any],
    x: float = 0,
    y: float = 0,
    cell_width: float = 120,
    cell_height: float = 36,
    gap: float = 4,
) -> Dict[str, Any]:
    """Compute positions for a hashmap/dictionary visualization."""
    title = {"x": x + cell_width / 2, "y": y, "text": "HashMap"}
    entry_list = []
    current_y = y + 40

    for key, value in entries.items():
        entry_list.append(
            {
                "x": float(x),
                "y": float(current_y),
                "width": float(cell_width),
                "height": float(cell_height),
                "key": str(key),
                "value": str(value),
            }
        )
        current_y += cell_height + gap

    return {
        "title": title,
        "entries": entry_list,
        "total_width": float(cell_width),
        "total_height": float(current_y - y),
    }


def layout_stack_queue(
    values: List[Any],
    x: float = 0,
    y: float = 0,
    cell_width: float = 60,
    cell_height: float = 40,
    gap: float = 4,
    kind: str = "stack",
) -> Dict[str, Any]:
    """Compute positions for a stack or queue."""
    cells = []
    labels = {}

    if kind == "stack":
        total_height = len(values) * (cell_height + gap) - gap if values else 0
        total_width = cell_width
        for i, val in enumerate(values):
            cy = y + (len(values) - 1 - i) * (cell_height + gap)
            cells.append(
                {
                    "x": float(x),
                    "y": float(cy),
                    "width": float(cell_width),
                    "height": float(cell_height),
                    "value": val,
                    "index": i,
                }
            )
            if i == len(values) - 1:
                labels["top"] = {
                    "x": float(x - 40),
                    "y": float(cy + cell_height / 2),
                }
    else:
        total_width = len(values) * (cell_width + gap) - gap if values else 0
        total_height = cell_height
        for i, val in enumerate(values):
            cx = x + i * (cell_width + gap)
            cells.append(
                {
                    "x": float(cx),
                    "y": float(y),
                    "width": float(cell_width),
                    "height": float(cell_height),
                    "value": val,
                    "index": i,
                }
            )
            if i == 0:
                labels["front"] = {
                    "x": float(cx + cell_width / 2),
                    "y": float(y + cell_height + 20),
                }
            if i == len(values) - 1:
                labels["rear"] = {
                    "x": float(cx + cell_width / 2),
                    "y": float(y - 20),
                }

    return {
        "cells": cells,
        "labels": labels,
        "total_width": float(total_width),
        "total_height": float(total_height),
    }


def layout_set(
    values: List[Any],
    x: float = 0,
    y: float = 0,
    cell_width: float = 50,
    cell_height: float = 40,
    gap: float = 6,
    max_per_row: int = 8,
) -> Dict[str, Any]:
    """Compute positions for a set visualization."""
    title = {"x": x, "y": y, "text": "Set"}
    cells = []
    current_x = x
    current_y = y + 30
    row_count = 0

    for i, val in enumerate(values):
        if row_count >= max_per_row:
            row_count = 0
            current_x = x
            current_y += cell_height + gap
        cells.append(
            {
                "x": float(current_x),
                "y": float(current_y),
                "width": float(cell_width),
                "height": float(cell_height),
                "value": val,
                "index": i,
            }
        )
        current_x += cell_width + gap
        row_count += 1

    total_width = min(len(values), max_per_row) * (cell_width + gap) - gap if values else 0
    total_height = current_y - y + cell_height

    return {
        "title": title,
        "cells": cells,
        "total_width": float(total_width),
        "total_height": float(total_height),
    }


def layout_priority_queue(
    values: List[Any],
    x: float = 0,
    y: float = 0,
    cell_width: float = 50,
    cell_height: float = 40,
    gap: float = 4,
) -> Dict[str, Any]:
    """Compute positions for a priority queue (displayed as horizontal array with label)."""
    result = layout_array(values, x, y + 25, cell_width, cell_height, gap)
    result["pq_label"] = {"x": x, "y": y, "text": "Priority Queue"}
    result["total_height"] += 25
    return result
