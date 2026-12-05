"""Example: a tour of every data structure the visualizer can draw.

Usage:
    uv run python examples/data_structures_tour.py
"""

from code_visualizer import visualize_trace_diagram

TREE = [4, 2, 7, 1, 3, 6, 9]
GRID = [[1, 1, 0, 0], [1, 0, 0, 1], [0, 0, 1, 1]]
GRAPH = {
    "type": "graph",
    "label": "graph",
    "nodes": ["A", "B", "C", "D", "E"],
    "edges": [
        {"from": "A", "to": "B", "weight": 4},
        {"from": "A", "to": "C", "weight": 1},
        {"from": "C", "to": "B", "weight": 2},
        {"from": "B", "to": "D", "weight": 5},
        {"from": "C", "to": "D", "weight": 8},
        {"from": "D", "to": "E", "weight": 3},
    ],
    "directed": True,
}

steps = [
    {
        "description": "Start: push the root onto the stack, mark the first grid cell and seed the heap.",
        "variables": {"visited": 0, "best": None},
        "data_structures": [
            {"type": "tree", "label": "root", "data": TREE, "highlights": {"0": "current"}, "pointers": {"node": 0}},
            {"type": "stack", "label": "stack", "data": [4]},
            {
                "type": "matrix",
                "label": "grid",
                "data": GRID,
                "highlights": {"0,0": "current"},
                "pointers": {"p": [0, 0]},
            },
            {"type": "heap", "label": "pq", "data": [1, 3, 2]},
            {**GRAPH, "highlights": {"A": "current"}},
            {"type": "set", "label": "seen", "data": ["A"]},
            {"type": "linkedlist", "label": "head", "data": [3, 2, 0, -4], "pointers": {"slow": 0, "fast": 0}},
        ],
    },
    {
        "description": "Pop 4, push its children 2 and 7. Relax A→C (1) and A→B (4). Move slow one step and fast two.",
        "variables": {"visited": 1, "best": 4},
        "data_structures": [
            {
                "type": "tree",
                "label": "root",
                "data": TREE,
                "highlights": {"0": "visited", "1": "highlighted", "2": "highlighted"},
                "pointers": {"node": 1},
            },
            {"type": "stack", "label": "stack", "data": [7, 2]},
            {
                "type": "matrix",
                "label": "grid",
                "data": [[2, 1, 0, 0], [1, 0, 0, 1], [0, 0, 1, 1]],
                "highlights": {"0,0": "visited", "0,1": "current", "1,0": "comparing"},
                "pointers": {"p": [0, 1]},
            },
            {"type": "heap", "label": "pq", "data": [1, 3, 2, 5], "highlights": {"3": "current"}},
            {
                **GRAPH,
                "highlights": {"A": "visited", "B": "highlighted", "C": "current"},
                "highlighted_edges": [["A", "C"], ["A", "B"]],
            },
            {"type": "set", "label": "seen", "data": ["A", "C", "B"]},
            {
                "type": "linkedlist",
                "label": "head",
                "data": [3, 2, 0, -4],
                "pointers": {"slow": 1, "fast": 2},
                "connections": [[3, 1]],
            },
        ],
    },
    {
        "description": "Finished: the answer is highlighted everywhere it appears.",
        "variables": {"visited": 7, "best": 9},
        "data_structures": [
            {"type": "tree", "label": "root", "data": TREE, "highlights": {"0": "found", "2": "found", "6": "success"}},
            {"type": "stack", "label": "stack", "data": []},
            {
                "type": "matrix",
                "label": "grid",
                "data": [[2, 2, 0, 0], [2, 0, 0, 3], [0, 0, 3, 3]],
                "highlights": {"0,0": "success", "0,1": "success", "1,0": "success"},
            },
            {"type": "heap", "label": "pq", "data": [2, 3, 5], "highlights": {"0": "found"}},
            {
                **GRAPH,
                "highlights": {"A": "success", "C": "success", "B": "success", "D": "success", "E": "found"},
                "highlighted_edges": [["A", "C"], ["C", "B"], ["B", "D"], ["D", "E"]],
            },
            {"type": "set", "label": "seen", "data": ["A", "C", "B", "D", "E"]},
            {
                "type": "linkedlist",
                "label": "head",
                "data": [3, 2, 0, -4],
                "pointers": {"slow": 1, "fast": 1},
                "highlights": {"1": "found"},
                "connections": [[3, 1]],
            },
        ],
    },
]

result = visualize_trace_diagram(title="Data structure tour", steps=steps)
print(result["message"])
