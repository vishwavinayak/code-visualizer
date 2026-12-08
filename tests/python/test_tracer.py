"""The tracer runs real solutions: these tests pin exact runtime values."""

from pathlib import Path

import pytest

from code_visualizer.cli import main
from code_visualizer.tracer import TraceError, parse_test_input, trace_solution

SOLUTIONS = Path(__file__).resolve().parents[2] / "examples" / "solutions"


def run(name: str, test_input: str, **kw):
    return trace_solution((SOLUTIONS / name).read_text(), test_input, **kw)


def structure(step: dict, label: str) -> dict:
    return next(d for d in step["data_structures"] if d["label"] == label)


def test_parses_leetcode_input_formats():
    assert parse_test_input("nums = [2,7,11,15], target = 9")[0] == [("nums", [2, 7, 11, 15]), ("target", 9)]
    assert parse_test_input('s = "a,b", k = 2')[0] == [("s", "a,b"), ("k", 2)]
    assert parse_test_input("[2,7,11,15]\n9")[0] == [(None, [2, 7, 11, 15]), (None, 9)]
    assert parse_test_input("root = [3,9,null,true]")[0] == [("root", [3, 9, None, True])]


def test_two_sum_records_every_line_with_real_values():
    trace = run("two_sum.py", "nums = [2,7,11,15], target = 9")
    assert trace["result"] == [0, 1]
    assert [s["line"] for s in trace["steps"]] == [4, 5, 6, 7, 9, 6, 7, 8]
    second_iteration = trace["steps"][5]
    assert second_iteration["variables"] == {"target": 9, "i": 1, "x": 7}
    assert structure(second_iteration, "nums")["pointers"] == {"i": 1}
    assert structure(second_iteration, "seen")["data"] == {"2": 0}
    assert trace["steps"][4]["description"] == "seen[2] = 0."
    assert trace["steps"][6]["description"] == "target - x in seen is true."
    assert trace["steps"][-1]["variables"]["return"] == [0, 1]


def test_linked_list_cycle_draws_the_back_link_and_both_pointers():
    trace = run("linked_list_cycle.py", "head = [3,2,0,-4], pos = 1")
    assert trace["result"] is True
    last = structure(trace["steps"][-1], "head")
    assert last["data"] == [3, 2, 0, -4]
    assert last["connections"] == [[3, 1]]
    assert last["pointers"] == {"slow": 3, "fast": 3}


def test_reverse_linked_list_keeps_list_names_stable():
    trace = run("reverse_linked_list.py", "head = [1,2,3,4,5]")
    assert trace["result"] == [5, 4, 3, 2, 1]
    labels = {d["label"] for s in trace["steps"] for d in s["data_structures"]}
    assert labels == {"head", "nxt"}
    final = trace["steps"][-1]["data_structures"]
    assert [(d["label"], d["data"]) for d in final] == [("head", [5, 4, 3, 2, 1])]
    assert final[0]["pointers"] == {"head": 4, "prev": 0}


def test_recursion_shows_the_whole_tree_with_the_current_call_as_a_pointer():
    trace = run("invert_binary_tree.py", "root = [4,2,7,1,3,6,9]")
    assert trace["result"] == [4, 7, 2, 9, 6, 3, 1]
    calls = [s for s in trace["steps"] if s["description"].startswith("Call invertTree(root=7)")]
    assert calls and structure(calls[0], "root")["pointers"] == {"root": 1}
    assert structure(trace["steps"][2], "root")["data"] == [4, 7, 2, 6, 9, 1, 3]
    assert trace["steps"][2]["description"] == "root is now [4, 7, 2, 6, 9, 1, 3]."


def test_sliding_window_uses_a_queue_and_index_pointers():
    trace = run("sliding_window_maximum.py", "nums = [1,3,-1,-3,5,3,6,7], k = 3")
    assert trace["result"] == [3, 3, 5, 5, 6, 7]
    kinds = {d["label"]: d["type"] for s in trace["steps"] for d in s["data_structures"]}
    assert kinds == {"nums": "array", "dq": "queue", "res": "array"}
    assert any(s["description"] == "dq.pop() → 0." for s in trace["steps"])


def test_grid_problems_use_a_matrix_with_a_cell_pointer():
    trace = run("number_of_islands.py", 'grid = [["1","1","0"],["1","0","0"],["0","0","1"]]')
    assert trace["result"] == 2
    assert any(s["description"].startswith("grid[0][0] = '0'") for s in trace["steps"])
    assert any(structure(s, "grid").get("pointers") == {"r,c": [0, 0]} for s in trace["steps"])


def test_long_runs_are_thinned_to_max_steps():
    trace = run("sliding_window_maximum.py", "nums = [1,3,-1,-3,5,3,6,7], k = 3", max_steps=20)
    assert len(trace["steps"]) <= 20
    assert trace["steps"][0]["description"].startswith("Call maxSlidingWindow")
    assert trace["steps"][-1]["variables"]["return"] == [3, 3, 5, 5, 6, 7]


def test_heapq_lists_are_heaps():
    code = """class Solution:
    def findKthLargest(self, nums: List[int], k: int) -> int:
        h = []
        for x in nums:
            heapq.heappush(h, x)
            if len(h) > k:
                heapq.heappop(h)
        return h[0]
"""
    trace = trace_solution(code, "nums = [3,2,1,5,6,4], k = 2")
    assert trace["result"] == 5
    assert structure(trace["steps"][-1], "h") == {
        "type": "heap",
        "label": "h",
        "data": [5, 6],
        "pointers": {},
        "highlights": {},
    }


def test_a_crash_becomes_an_error_step():
    code = "class Solution:\n    def f(self, nums: List[int]) -> int:\n        return nums[5]\n"
    trace = trace_solution(code, "nums = [1,2]")
    assert trace["error"] == "IndexError: list index out of range"
    assert trace["steps"][-1]["line"] == 3
    assert trace["steps"][-1]["description"].startswith("Error: IndexError")


@pytest.mark.parametrize(
    ("code", "message"),
    [
        ("class Solution:\n    def f(self, n: int) -> int:\n        while True:\n            n += 1\n", "loop forever"),
        ("class Solution:\n    def f(self, n):\n        return (\n", "Syntax error on line 3"),
        ("def f(n):\n    return n\n", "No class Solution"),
        ("class Solution:\n    def f(self, a, b):\n        return a\n", "no value for 'b'"),
    ],
)
def test_problems_are_reported_as_trace_errors(code, message):
    with pytest.raises(TraceError, match=message):
        trace_solution(code, "n = 1", max_events=5000)


def test_cli_run_writes_html_and_json(tmp_path, capsys):
    out_json = tmp_path / "trace.json"
    code = main(
        [
            "run",
            str(SOLUTIONS / "two_sum.py"),
            "--input",
            "nums = [2,7,11,15], target = 9",
            "-o",
            str(tmp_path),
            "--json",
            str(out_json),
        ]
    )
    assert code == 0
    assert "8 steps, returned [0, 1]" in capsys.readouterr().out
    assert list(tmp_path.glob("*.html"))
    assert '"source": "run"' in out_json.read_text()


def test_cli_run_reports_trace_errors(tmp_path, capsys):
    bad = tmp_path / "bad.py"
    bad.write_text("def f(): pass\n")
    assert main(["run", str(bad), "--input", "x = 1", "-o", str(tmp_path)]) == 1
    assert "No class Solution" in capsys.readouterr().err
