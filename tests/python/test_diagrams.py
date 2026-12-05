"""Tests for the MCP visualization tools — end-to-end HTML generation and colors."""

import json
import re
import shutil
import tempfile
from pathlib import Path

from code_visualizer.html_renderer import render_trace_html
from code_visualizer.primitives.colors import PALETTE, get_color, get_step_color
from code_visualizer.tools.visualize_array import (
    visualize_array_diagram,
    visualize_hashmap_diagram,
)
from code_visualizer.tools.visualize_graph import visualize_graph_diagram
from code_visualizer.tools.visualize_linkedlist import visualize_linkedlist_diagram
from code_visualizer.tools.visualize_trace import visualize_trace_diagram
from code_visualizer.tools.visualize_tree import visualize_tree_diagram


def _assert_valid_html_output(result: dict, expected_title: str) -> str:
    assert "filepath" in result
    assert result["output_format"] == "html"
    path = Path(result["filepath"])
    assert path.exists()
    assert path.suffix == ".html"
    content = path.read_text(encoding="utf-8")
    assert "<!DOCTYPE html>" in content
    assert expected_title in content
    assert "TRACE_DATA" in content
    return content


class TestColors:
    def test_palette_has_expected_keys(self):
        for key in ("default", "current", "highlighted", "visited", "found", "pointer_a"):
            assert key in PALETTE
            assert "fill" in PALETTE[key]
            assert "stroke" in PALETTE[key]

    def test_get_color_fallback(self):
        assert get_color("nonexistent") == PALETTE["default"]

    def test_step_colors_cycle(self):
        c0 = get_step_color(0)
        c8 = get_step_color(8)
        assert c0 == c8


class TestVisualizeArray:
    def setup_method(self):
        self.output_dir = tempfile.mkdtemp()

    def teardown_method(self):
        shutil.rmtree(self.output_dir, ignore_errors=True)

    def test_basic_array(self):
        result = visualize_array_diagram(
            title="Test Array",
            array=[2, 7, 11, 15],
            output_dir=self.output_dir,
        )
        _assert_valid_html_output(result, "Test Array")

    def test_array_with_highlights_and_pointers(self):
        result = visualize_array_diagram(
            title="Binary Search",
            array=[1, 3, 5, 7, 9],
            pointers={"mid": 2},
            highlights={2: "current"},
            annotations=["Check mid=5, target=7, go right"],
            step_number=1,
            output_dir=self.output_dir,
        )
        content = _assert_valid_html_output(result, "Binary Search")
        assert "step_1" in result["filepath"]
        assert "Check mid=5, target=7, go right" in content

    def test_hashmap(self):
        result = visualize_hashmap_diagram(
            title="Freq Map",
            hashmap={"a": 2, "b": 1},
            highlights={"a": "found"},
            output_dir=self.output_dir,
        )
        _assert_valid_html_output(result, "Freq Map")


class TestVisualizeLinkedList:
    def setup_method(self):
        self.output_dir = tempfile.mkdtemp()

    def teardown_method(self):
        shutil.rmtree(self.output_dir, ignore_errors=True)

    def test_linkedlist_with_pointers_and_cycle(self):
        result = visualize_linkedlist_diagram(
            title="Floyd Cycle Detection",
            nodes=[1, 2, 3, 4, 5],
            pointers={"slow": 1, "fast": 3},
            highlights={1: "pointer_a", 3: "pointer_b"},
            connections=[(4, 1)],
            annotations=["Cycle detected"],
            output_dir=self.output_dir,
        )
        content = _assert_valid_html_output(result, "Floyd Cycle Detection")
        assert "Cycle detected" in content


class TestVisualizeTree:
    def setup_method(self):
        self.output_dir = tempfile.mkdtemp()

    def teardown_method(self):
        shutil.rmtree(self.output_dir, ignore_errors=True)

    def test_tree_with_highlights(self):
        tree = {
            "val": 4,
            "left": {"val": 2, "left": None, "right": None},
            "right": {"val": 6, "left": None, "right": None},
        }
        result = visualize_tree_diagram(
            title="BST Traversal",
            tree=tree,
            highlights={"4": "current", "2": "visited"},
            current_node="4",
            annotations=["Visiting root node 4"],
            step_number=1,
            output_dir=self.output_dir,
        )
        content = _assert_valid_html_output(result, "BST Traversal")
        assert "Visiting root node 4" in content


class TestVisualizeGraph:
    def setup_method(self):
        self.output_dir = tempfile.mkdtemp()

    def teardown_method(self):
        shutil.rmtree(self.output_dir, ignore_errors=True)

    def test_weighted_graph(self):
        result = visualize_graph_diagram(
            title="Dijkstra",
            nodes=["A", "B", "C"],
            edges=[
                {"from": "A", "to": "B", "weight": 4},
                {"from": "A", "to": "C", "weight": 2},
            ],
            directed=True,
            highlights={"A": "current", "C": "visited"},
            output_dir=self.output_dir,
        )
        _assert_valid_html_output(result, "Dijkstra")


class TestVisualizeTrace:
    def setup_method(self):
        self.output_dir = tempfile.mkdtemp()

    def teardown_method(self):
        shutil.rmtree(self.output_dir, ignore_errors=True)

    def test_two_sum_trace_html(self):
        steps = [
            {
                "step_number": 1,
                "description": "Initialize hashmap, check index 0",
                "data_structures": [
                    {"type": "array", "data": [2, 7, 11, 15], "pointers": {"i": 0}},
                    {"type": "hashmap", "data": {}},
                ],
            },
            {
                "step_number": 2,
                "description": "Found complement! Return [0, 1]",
                "data_structures": [
                    {
                        "type": "array",
                        "data": [2, 7, 11, 15],
                        "highlights": {"0": "visited", "1": "found"},
                        "pointers": {"i": 1},
                    },
                    {
                        "type": "hashmap",
                        "data": {"2": "0"},
                        "highlights": {"2": "found"},
                    },
                ],
            },
        ]

        result = visualize_trace_diagram(
            title="Two Sum HTML Trace",
            steps=steps,
            output_dir=self.output_dir,
        )
        assert result["step_count"] == 2
        content = _assert_valid_html_output(result, "Two Sum HTML Trace")
        assert "Found complement! Return [0, 1]" in content


class TestSharedRenderer:
    def setup_method(self):
        self.output_dir = tempfile.mkdtemp()

    def teardown_method(self):
        shutil.rmtree(self.output_dir, ignore_errors=True)

    def test_embeds_extension_renderer(self):
        result = visualize_trace_diagram(
            title="Shared", steps=[{"description": "x", "data_structures": []}], output_dir=self.output_dir
        )
        content = Path(result["filepath"]).read_text(encoding="utf-8")
        assert "function createVisualizerPlayer" in content
        assert not re.search(r"^export\s", content, re.MULTILINE)
        assert "__PLAYER_JS__" not in content and "__STYLES__" not in content

    def test_user_data_cannot_break_out_of_script(self):
        evil = "</script><img src=x onerror=alert(1)>"
        html = render_trace_html(evil, [{"description": evil, "data_structures": [{"type": "array", "data": [evil]}]}])
        assert html.count("</script>") == 1
        assert "<img" not in html
        payload = html.split("const TRACE_DATA = ", 1)[1].split(";\nconst $", 1)[0]
        assert json.loads(payload)["steps"][0]["description"] == evil

    def test_placeholders_in_user_data_are_not_substituted(self):
        html = render_trace_html("__STYLES__", [{"description": "__PLAYER_JS__", "data_structures": []}])
        payload = html.split("const TRACE_DATA = ", 1)[1].split(";\nconst $", 1)[0]
        assert json.loads(payload) == {"title": "__STYLES__", "steps": [{"description": "__PLAYER_JS__", "data_structures": []}]}

    def test_code_is_embedded_for_line_tracking(self):
        code = "def f(x):\n    return x + 1"
        result = visualize_trace_diagram(
            title="With Code",
            steps=[{"description": "ret", "line": 2, "data_structures": []}],
            output_dir=self.output_dir,
            code=code,
        )
        content = Path(result["filepath"]).read_text(encoding="utf-8")
        payload = content.split("const TRACE_DATA = ", 1)[1].split(";\nconst $", 1)[0]
        assert json.loads(payload)["code"] == code
