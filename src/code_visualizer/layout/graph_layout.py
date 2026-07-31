"""Graph layout using circular positioning."""

import math
from typing import List, Dict, Any


def layout_graph(
    nodes: List[str],
    edges: List[Dict[str, Any]],
    x: float = 400,
    y: float = 300,
    radius: float = 200,
    directed: bool = True,
) -> Dict[str, Any]:
    """Graph layout using circular positioning."""
    nodes_data = []
    edges_data = []
    n = len(nodes)
    node_positions = {}

    for i, node_label in enumerate(nodes):
        angle = i * (2 * math.pi / n) - (math.pi / 2)
        cx = x + radius * math.cos(angle)
        cy = y + radius * math.sin(angle)

        node_id = f"node_{i}"
        node_positions[node_label] = {"id": node_id, "cx": cx, "cy": cy}
        nodes_data.append(
            {
                "id": node_id,
                "label": node_label,
                "cx": float(cx),
                "cy": float(cy),
                "radius": 30.0,
            }
        )

    for edge in edges:
        from_label = edge["from"]
        to_label = edge["to"]
        weight = edge.get("weight")

        if from_label in node_positions and to_label in node_positions:
            from_pos = node_positions[from_label]
            to_pos = node_positions[to_label]
            mid_x = (from_pos["cx"] + to_pos["cx"]) / 2
            mid_y = (from_pos["cy"] + to_pos["cy"]) / 2

            edge_info = {
                "from_id": from_pos["id"],
                "from_cx": float(from_pos["cx"]),
                "from_cy": float(from_pos["cy"]),
                "to_id": to_pos["id"],
                "to_cx": float(to_pos["cx"]),
                "to_cy": float(to_pos["cy"]),
                "label_x": float(mid_x),
                "label_y": float(mid_y),
            }
            if weight is not None:
                edge_info["weight"] = weight
            edges_data.append(edge_info)

    return {
        "nodes": nodes_data,
        "edges": edges_data,
        "total_width": float(radius * 2 + 100),
        "total_height": float(radius * 2 + 100),
    }
