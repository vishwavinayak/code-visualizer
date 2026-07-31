"""Tests for the MCP visualization tools — end-to-end diagram generation."""

import json
import os
import tempfile
import shutil
from pathlib import Path

from code_visualizer.tools.visualize_array import visualize_array_diagram
from code_visualizer.tools.visualize_linkedlist import visualize_linkedlist_diagram
from code_visualizer.tools.visualize_tree import visualize_tree_diagram
from code_visualizer.tools.visualize_graph import visualize_graph_diagram
from code_visualizer.tools.visualize_trace import visualize_trace_diagram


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
        assert "filepath" in result
        assert result["element_count"] > 0
        assert Path(result["filepath"]).exists()

        # Verify file is valid JSON
        with open(result["filepath"]) as f:
            doc = json.load(f)
        assert doc["type"] == "excalidraw"
        assert doc["version"] == 2
        assert len(doc["elements"]) > 0

    def test_array_with_highlights(self):
        result = visualize_array_diagram(
            title="Highlighted Array",
            array=[1, 2, 3, 4, 5],
            highlights={0: "visited", 2: "current", 4: "found"},
            output_dir=self.output_dir,
        )
        assert result["element_count"] > 0

    def test_array_with_pointers(self):
        result = visualize_array_diagram(
            title="Two Pointer",
            array=[1, 2, 3, 4, 5],
            pointers={"left": 0, "right": 4},
            output_dir=self.output_dir,
        )
        assert result["element_count"] > 0

    def test_array_with_step_number(self):
        result = visualize_array_diagram(
            title="Binary Search",
            array=[1, 3, 5, 7, 9],
            pointers={"mid": 2},
            highlights={2: "current"},
            annotations=["Check mid=5, target=7, go right"],
            step_number=1,
            output_dir=self.output_dir,
        )
        assert Path(result["filepath"]).exists()
        assert "step_1" in result["filepath"]


class TestVisualizeLinkedList:
    def setup_method(self):
        self.output_dir = tempfile.mkdtemp()

    def teardown_method(self):
        shutil.rmtree(self.output_dir, ignore_errors=True)

    def test_basic_linkedlist(self):
        result = visualize_linkedlist_diagram(
            title="Basic List",
            nodes=[1, 2, 3, 4, 5],
            output_dir=self.output_dir,
        )
        assert result["element_count"] > 0
        assert Path(result["filepath"]).exists()

    def test_linkedlist_with_pointers(self):
        result = visualize_linkedlist_diagram(
            title="Floyd's Algorithm",
            nodes=[1, 2, 3, 4, 5],
            pointers={"slow": 1, "fast": 3},
            highlights={1: "pointer_a", 3: "pointer_b"},
            output_dir=self.output_dir,
        )
        assert result["element_count"] > 0

    def test_linkedlist_with_cycle(self):
        result = visualize_linkedlist_diagram(
            title="Cycle Detection",
            nodes=[1, 2, 3, 4, 5],
            connections=[(4, 1)],
            annotations=["Cycle detected: 5 → 2"],
            output_dir=self.output_dir,
        )
        assert result["element_count"] > 0


class TestVisualizeTree:
    def setup_method(self):
        self.output_dir = tempfile.mkdtemp()

    def teardown_method(self):
        shutil.rmtree(self.output_dir, ignore_errors=True)

    def test_basic_tree(self):
        tree = {
            "val": 4,
            "left": {
                "val": 2,
                "left": {"val": 1, "left": None, "right": None},
                "right": {"val": 3, "left": None, "right": None},
            },
            "right": {
                "val": 6,
                "left": {"val": 5, "left": None, "right": None},
                "right": {"val": 7, "left": None, "right": None},
            },
        }
        result = visualize_tree_diagram(
            title="BST Inorder",
            tree=tree,
            output_dir=self.output_dir,
        )
        assert result["element_count"] > 0
        assert Path(result["filepath"]).exists()

    def test_tree_with_highlights(self):
        tree = {
            "val": 1,
            "left": {"val": 2, "left": None, "right": None},
            "right": {"val": 3, "left": None, "right": None},
        }
        result = visualize_tree_diagram(
            title="Tree Traversal",
            tree=tree,
            highlights={"1": "current", "2": "visited"},
            current_node="1",
            annotations=["Visiting root node 1"],
            step_number=1,
            output_dir=self.output_dir,
        )
        assert result["element_count"] > 0


class TestVisualizeGraph:
    def setup_method(self):
        self.output_dir = tempfile.mkdtemp()

    def teardown_method(self):
        shutil.rmtree(self.output_dir, ignore_errors=True)

    def test_basic_directed_graph(self):
        result = visualize_graph_diagram(
            title="BFS Graph",
            nodes=["A", "B", "C", "D", "E"],
            edges=[
                {"from": "A", "to": "B"},
                {"from": "A", "to": "C"},
                {"from": "B", "to": "D"},
                {"from": "C", "to": "D"},
                {"from": "D", "to": "E"},
            ],
            directed=True,
            output_dir=self.output_dir,
        )
        assert result["element_count"] > 0
        assert Path(result["filepath"]).exists()

    def test_weighted_graph(self):
        result = visualize_graph_diagram(
            title="Dijkstra",
            nodes=["A", "B", "C"],
            edges=[
                {"from": "A", "to": "B", "weight": 4},
                {"from": "A", "to": "C", "weight": 2},
                {"from": "B", "to": "C", "weight": 1},
            ],
            directed=False,
            highlights={"A": "current", "C": "visited"},
            output_dir=self.output_dir,
        )
        assert result["element_count"] > 0


class TestVisualizeTrace:
    def setup_method(self):
        self.output_dir = tempfile.mkdtemp()

    def teardown_method(self):
        shutil.rmtree(self.output_dir, ignore_errors=True)

    def test_two_sum_trace(self):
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
            title="Two Sum Complete Trace",
            steps=steps,
            output_dir=self.output_dir,
        )
        assert result["element_count"] > 0
        assert result["step_count"] == 2
        assert Path(result["filepath"]).exists()

        # Verify excalidraw format
        with open(result["filepath"]) as f:
            doc = json.load(f)
        assert doc["type"] == "excalidraw"


class TestExcalidrawFileFormat:
    """Verify all generated files conform to the Excalidraw JSON schema."""

    def setup_method(self):
        self.output_dir = tempfile.mkdtemp()

    def teardown_method(self):
        shutil.rmtree(self.output_dir, ignore_errors=True)

    def test_file_has_correct_structure(self):
        result = visualize_array_diagram(
            title="Format Check",
            array=[1, 2, 3],
            output_dir=self.output_dir,
        )
        with open(result["filepath"]) as f:
            doc = json.load(f)

        # Top-level structure
        assert doc["type"] == "excalidraw"
        assert doc["version"] == 2
        assert isinstance(doc["elements"], list)
        assert isinstance(doc["appState"], dict)
        assert isinstance(doc["files"], dict)
        assert doc["appState"]["viewBackgroundColor"] == "#1e1e1e"

    def test_elements_have_required_fields(self):
        result = visualize_array_diagram(
            title="Fields Check",
            array=[1, 2, 3],
            highlights={1: "current"},
            output_dir=self.output_dir,
        )
        with open(result["filepath"]) as f:
            doc = json.load(f)

        for elem in doc["elements"]:
            assert "id" in elem
            assert "type" in elem
            assert "x" in elem
            assert "y" in elem
            assert elem["type"] in ("rectangle", "text", "arrow", "ellipse", "line", "diamond")
