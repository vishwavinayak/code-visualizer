"""Binary tree and trie layout algorithms."""

from typing import Dict, Any, List, Optional
from collections import deque


def layout_binary_tree(
    tree_dict: Optional[Dict[str, Any]],
    x: float = 400,
    y: float = 60,
    node_radius: float = 25,
    h_spacing: float = 60,
    v_spacing: float = 80,
) -> Dict[str, Any]:
    """Binary tree layout using an in-order traversal to determine x-coordinates."""
    nodes_data = []
    edges_data = []
    null_markers = []

    if not tree_dict:
        return {
            "nodes": [],
            "edges": [],
            "null_markers": [],
            "total_width": 0.0,
            "total_height": 0.0,
        }

    node_id_counter = 0
    in_order_nodes = []

    def annotate_ids(node):
        nonlocal node_id_counter
        if not node:
            return None
        current_id = f"node_{node_id_counter}"
        node_id_counter += 1
        return {
            "id": current_id,
            "val": node.get("val"),
            "left": annotate_ids(node.get("left")),
            "right": annotate_ids(node.get("right")),
        }

    annotated_tree = annotate_ids(tree_dict)

    def in_order_traverse(node, depth, parent_id):
        if not node:
            if parent_id is not None:
                in_order_nodes.append(
                    {"is_null": True, "parent_id": parent_id, "depth": depth}
                )
            return
        in_order_traverse(node["left"], depth + 1, node["id"])
        in_order_nodes.append(
            {
                "is_null": False,
                "id": node["id"],
                "val": node["val"],
                "depth": depth,
                "node": node,
            }
        )
        in_order_traverse(node["right"], depth + 1, node["id"])

    in_order_traverse(annotated_tree, 0, None)

    total_nodes = len(in_order_nodes)
    start_x = x - (total_nodes - 1) * h_spacing / 2
    node_positions = {}
    max_depth = 0

    for i, item in enumerate(in_order_nodes):
        cx = start_x + i * h_spacing
        cy = y + item["depth"] * v_spacing
        max_depth = max(max_depth, item["depth"])

        if item["is_null"]:
            null_markers.append(
                {"cx": float(cx), "cy": float(cy), "parent_id": item["parent_id"]}
            )
        else:
            node_positions[item["id"]] = (cx, cy)
            nodes_data.append(
                {
                    "id": item["id"],
                    "val": item["val"],
                    "cx": float(cx),
                    "cy": float(cy),
                    "radius": float(node_radius),
                    "depth": item["depth"],
                }
            )

    # Filter null markers: only show when parent has exactly one child
    null_counts = {}
    for marker in null_markers:
        pid = marker["parent_id"]
        null_counts[pid] = null_counts.get(pid, 0) + 1
    filtered_null_markers = [
        m for m in null_markers if null_counts.get(m["parent_id"], 0) == 1
    ]

    def extract_edges(node):
        if not node:
            return
        current_id = node["id"]
        from_cx, from_cy = node_positions[current_id]
        for child_key in ["left", "right"]:
            child = node[child_key]
            if child:
                child_id = child["id"]
                to_cx, to_cy = node_positions[child_id]
                edges_data.append(
                    {
                        "from_id": current_id,
                        "from_cx": float(from_cx),
                        "from_cy": float(from_cy),
                        "to_id": child_id,
                        "to_cx": float(to_cx),
                        "to_cy": float(to_cy),
                    }
                )
                extract_edges(child)

    extract_edges(annotated_tree)

    return {
        "nodes": nodes_data,
        "edges": edges_data,
        "null_markers": filtered_null_markers,
        "total_width": float(total_nodes * h_spacing),
        "total_height": float((max_depth + 1) * v_spacing),
    }


def layout_heap(
    values_list: List[Any],
    x: float = 400,
    y: float = 60,
    node_radius: float = 25,
    h_spacing: float = 60,
    v_spacing: float = 80,
) -> Dict[str, Any]:
    """Convert a heap array to a binary tree layout."""
    if not values_list:
        return {
            "nodes": [],
            "edges": [],
            "null_markers": [],
            "total_width": 0.0,
            "total_height": 0.0,
        }

    def list_to_tree(idx):
        if idx >= len(values_list):
            return None
        return {
            "val": values_list[idx],
            "left": list_to_tree(2 * idx + 1),
            "right": list_to_tree(2 * idx + 2),
        }

    tree = list_to_tree(0)
    return layout_binary_tree(tree, x, y, node_radius, h_spacing, v_spacing)


def layout_trie(
    trie_dict: Dict[str, Any],
    x: float = 400,
    y: float = 60,
    node_radius: float = 20,
    h_spacing: float = 50,
    v_spacing: float = 70,
) -> Dict[str, Any]:
    """Layout a trie using BFS level-by-level horizontal spacing.

    trie_dict format:
        {'char': 'root', 'children': [{'char': 'a', 'is_end': True, 'children': [...]}, ...]}
    """
    nodes_data = []
    edges_data = []
    node_id_counter = 0

    # BFS
    queue = deque()
    queue.append((trie_dict, 0, None, None))  # (node, depth, parent_id, parent_pos)

    levels: Dict[int, list] = {}  # depth -> list of nodes
    all_items = []

    while queue:
        node, depth, parent_id, parent_pos = queue.popleft()
        current_id = f"trie_{node_id_counter}"
        node_id_counter += 1

        if depth not in levels:
            levels[depth] = []
        levels[depth].append(current_id)

        item = {
            "id": current_id,
            "char": node.get("char", ""),
            "is_end": node.get("is_end", False),
            "depth": depth,
            "parent_id": parent_id,
        }
        all_items.append(item)

        for child in node.get("children", []):
            queue.append((child, depth + 1, current_id, None))

    # Compute positions
    max_depth = max(levels.keys()) if levels else 0
    node_positions = {}

    for depth, ids in levels.items():
        n = len(ids)
        total_w = (n - 1) * h_spacing if n > 1 else 0
        start_x = x - total_w / 2
        cy = y + depth * v_spacing

        for i, nid in enumerate(ids):
            cx = start_x + i * h_spacing
            node_positions[nid] = (cx, cy)

    for item in all_items:
        cx, cy = node_positions[item["id"]]
        nodes_data.append(
            {
                "id": item["id"],
                "char": item["char"],
                "is_end": item["is_end"],
                "cx": float(cx),
                "cy": float(cy),
                "radius": float(node_radius),
                "depth": item["depth"],
            }
        )

        if item["parent_id"] and item["parent_id"] in node_positions:
            pcx, pcy = node_positions[item["parent_id"]]
            edges_data.append(
                {
                    "from_id": item["parent_id"],
                    "from_cx": float(pcx),
                    "from_cy": float(pcy),
                    "to_id": item["id"],
                    "to_cx": float(cx),
                    "to_cy": float(cy),
                    "label": item["char"],
                }
            )

    max_level_width = max(len(ids) for ids in levels.values()) if levels else 0
    total_width = max_level_width * h_spacing
    total_height = (max_depth + 1) * v_spacing

    return {
        "nodes": nodes_data,
        "edges": edges_data,
        "total_width": float(total_width),
        "total_height": float(total_height),
    }
