from pathlib import Path

from conftest import trace_payload

from code_visualizer import (
    visualize_array_diagram,
    visualize_graph_diagram,
    visualize_hashmap_diagram,
    visualize_linkedlist_diagram,
    visualize_trace_diagram,
    visualize_tree_diagram,
)


def _read(result: dict, title: str) -> dict:
    assert result["output_format"] == "html"
    path = Path(result["filepath"])
    assert path.suffix == ".html" and path.exists()
    html = path.read_text(encoding="utf-8")
    assert f"<title>{title}</title>" in html
    return trace_payload(html)


def test_trace_writes_every_step(output_dir):
    steps = [
        {"description": "init", "line": 1, "data_structures": [{"type": "array", "data": [2, 7]}]},
        {"description": "Found complement! Return [0, 1]", "data_structures": [{"type": "hashmap", "data": {"2": 0}}]},
    ]
    result = visualize_trace_diagram("Two Sum", steps, output_dir=output_dir, code="x")
    assert result["step_count"] == 2
    payload = _read(result, "Two Sum")
    assert payload["steps"] == steps
    assert payload["code"] == "x"


def test_array_snapshot(output_dir):
    result = visualize_array_diagram(
        "Binary Search",
        [1, 3, 5],
        highlights={1: "current"},
        pointers={"mid": 1},
        annotations=["Check mid"],
        step_number=1,
        output_dir=output_dir,
    )
    assert result["filepath"].endswith("binary_search_step_1.html")
    step = _read(result, "Binary Search")["steps"][0]
    assert step["description"] == "Check mid"
    ds = step["data_structures"][0]
    assert ds["highlights"] == {"1": "current"} and ds["pointers"] == {"mid": 1}


def test_hashmap_snapshot(output_dir):
    ds = _read(visualize_hashmap_diagram("Freq", {"a": 2}, highlights={"a": "found"}, output_dir=output_dir), "Freq")
    assert ds["steps"][0]["data_structures"][0]["type"] == "hashmap"


def test_linkedlist_snapshot_with_cycle(output_dir):
    result = visualize_linkedlist_diagram(
        "Floyd",
        [1, 2, 3],
        pointers={"slow": 0},
        connections=[(2, 0)],
        output_dir=output_dir,
    )
    ds = _read(result, "Floyd")["steps"][0]["data_structures"][0]
    assert ds["connections"] == [[2, 0]]


def test_tree_snapshot_accepts_level_order_lists(output_dir):
    result = visualize_tree_diagram("Tree", [3, 9, 20, None, None, 15, 7], current_node="0", output_dir=output_dir)
    ds = _read(result, "Tree")["steps"][0]["data_structures"][0]
    assert ds["data"][3] is None and ds["current_node"] == "0"


def test_graph_snapshot(output_dir):
    result = visualize_graph_diagram(
        "Dijkstra",
        ["A", "B"],
        [{"from": "A", "to": "B", "weight": 4}],
        highlighted_edges=[("A", "B")],
        output_dir=output_dir,
    )
    ds = _read(result, "Dijkstra")["steps"][0]["data_structures"][0]
    assert ds["highlighted_edges"] == [["A", "B"]]
