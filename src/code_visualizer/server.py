"""Code Algorithm Visualizer — MCP Server.

FastMCP server entry point that exposes visualization tools for
generating interactive HTML/SVG algorithm visualizations.
Always prefer generating a SINGLE HTML file containing all iterations.
"""

from __future__ import annotations

import json
import logging
import sys
from typing import Any

from mcp.server.fastmcp import FastMCP

from code_visualizer.tools.visualize_array import (
    visualize_array_diagram,
    visualize_hashmap_diagram,
)
from code_visualizer.tools.visualize_linkedlist import visualize_linkedlist_diagram
from code_visualizer.tools.visualize_tree import visualize_tree_diagram
from code_visualizer.tools.visualize_graph import visualize_graph_diagram
from code_visualizer.tools.visualize_trace import visualize_trace_diagram
from code_visualizer.primitives.colors import PALETTE

# Configure logging to stderr (stdout is reserved for MCP JSON-RPC)
logging.basicConfig(
    level=logging.INFO,
    stream=sys.stderr,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

mcp = FastMCP(
    name="code-visualizer",
    instructions=(
        "A LeetCode algorithm visualization server that generates interactive HTML/SVG traces. "
        "IMPORTANT: Always prefer the `visualize_trace` tool to generate a SINGLE HTML file "
        "containing all iterations of the algorithm. Each tool generates a .html "
        "file in the output/ directory."
    ),
)


@mcp.tool()
def visualize_trace(
    title: str,
    steps: list[dict[str, Any]],
    code: str | None = None,
) -> str:
    """Generate a SINGLE interactive HTML player containing ALL iterations of an algorithm.

    ALWAYS USE THIS TOOL for complete LeetCode solutions!

    Args:
        title: Problem title (e.g., "Sliding Window Maximum — nums=[8,7,6,9], k=2").
        steps: List of step dicts, each a snapshot AFTER the step's action:
            - description (str): What happens in this step, citing concrete values.
            - line (int, optional): 1-based line of `code` executed in this step.
            - variables (dict, optional): Scalar variables, e.g. {"i": 2, "best": 5}.
            - data_structures (list): Include every structure on every step with a
              stable label, so the player can mark what changed. Each has:
                - type: "array"|"queue"|"stack"|"set"|"hashmap"|"matrix"|"linkedlist"|
                        "tree"|"heap"|"priority_queue"|"graph"
                - label: variable name (e.g. "nums")
                - data: list for array/queue/stack/set/linkedlist/heap; object for
                  hashmap; list of rows for matrix; LeetCode level-order list
                  (e.g. [3,9,20,null,null,15,7]) for tree.
                - pointers: {"l": 0, "r": 1} (optional; matrix uses {"p": [r, c]})
                - highlights: {"0": "current", "1": "found"} (optional; keyed by index,
                  "r,c" for matrix, list position for level-order trees)
                - graph only: "nodes", "edges" [{"from","to","weight"}], "directed",
                  "highlighted_edges" [[from, to]].
                - linkedlist only: "connections" [[tail_index, target_index]] for cycles.
        code: Optional solution source code shown beside the player with the
            current `line` highlighted.

    Returns:
        JSON string with filepath and step count.
    """
    result = visualize_trace_diagram(
        title=title,
        steps=steps,
        code=code,
    )
    return json.dumps(result, indent=2)


@mcp.tool()
def visualize_array(
    title: str,
    array: list[int | float | str],
    highlights: dict[int, str] | None = None,
    pointers: dict[str, int] | None = None,
    annotations: list[str] | None = None,
    step_number: int | None = None,
) -> str:
    """Visualize a single array snapshot with highlighted cells and pointer arrows.

    Args:
        title: Diagram title.
        array: Array values (e.g., [2, 7, 11, 15]).
        highlights: {index: color_name} for highlighted cells.
        pointers: {pointer_name: index} (e.g., {"left": 0, "right": 5}).
        annotations: Text annotations below the diagram.
        step_number: Optional step number.
    """
    result = visualize_array_diagram(
        title=title, array=array, highlights=highlights,
        pointers=pointers, annotations=annotations, step_number=step_number,
    )
    return json.dumps(result, indent=2)


@mcp.tool()
def visualize_linkedlist(
    title: str,
    nodes: list[int | float | str],
    pointers: dict[str, int] | None = None,
    highlights: dict[int, str] | None = None,
    connections: list[list[int]] | None = None,
    annotations: list[str] | None = None,
    step_number: int | None = None,
) -> str:
    """Visualize a linked list with nodes, next-pointers, and named pointers.

    Args:
        title: Diagram title.
        nodes: Node values in order.
        pointers: {pointer_name: node_index}.
        highlights: {node_index: color_name}.
        connections: Extra edges as [[from_index, to_index]] for cycles.
        annotations: Text annotations.
        step_number: Optional step number.
    """
    conn_tuples = [tuple(c) for c in connections] if connections else None
    result = visualize_linkedlist_diagram(
        title=title, nodes=nodes, pointers=pointers, highlights=highlights,
        connections=conn_tuples, annotations=annotations, step_number=step_number,
    )
    return json.dumps(result, indent=2)


@mcp.tool()
def visualize_tree(
    title: str,
    tree: dict[str, Any],
    highlights: dict[str, str] | None = None,
    current_node: str | None = None,
    annotations: list[str] | None = None,
    show_values: bool = True,
    step_number: int | None = None,
) -> str:
    """Visualize a binary tree with traversal highlighting.

    Args:
        title: Diagram title.
        tree: Nested tree: {"val": 1, "left": {"val": 2}, "right": {"val": 3}}.
        highlights: {node_value_str: color_name}.
        current_node: Value of currently visited node.
        annotations: Text annotations.
        show_values: Show values inside nodes.
        step_number: Optional step number.
    """
    result = visualize_tree_diagram(
        title=title, tree=tree, highlights=highlights, current_node=current_node,
        annotations=annotations, show_values=show_values, step_number=step_number,
    )
    return json.dumps(result, indent=2)


@mcp.tool()
def visualize_graph(
    title: str,
    nodes: list[str],
    edges: list[dict[str, Any]],
    directed: bool = True,
    highlights: dict[str, str] | None = None,
    highlighted_edges: list[list[str]] | None = None,
    annotations: list[str] | None = None,
    step_number: int | None = None,
) -> str:
    """Visualize a graph with circular layout and edge highlighting.

    Args:
        title: Diagram title.
        nodes: Node labels (e.g., ["A", "B", "C"]).
        edges: [{"from": "A", "to": "B", "weight": 5}].
        directed: True for directed, False for undirected.
        highlights: {node_label: color_name}.
        highlighted_edges: [[from, to]] pairs to highlight.
        annotations: Text annotations.
        step_number: Optional step number.
    """
    edge_tuples = [tuple(e) for e in highlighted_edges] if highlighted_edges else None
    result = visualize_graph_diagram(
        title=title, nodes=nodes, edges=edges, directed=directed,
        highlights=highlights, highlighted_edges=edge_tuples,
        annotations=annotations, step_number=step_number,
    )
    return json.dumps(result, indent=2)


@mcp.tool()
def visualize_hashmap(
    title: str,
    hashmap: dict[str, Any],
    highlights: dict[str, str] | None = None,
    annotations: list[str] | None = None,
    step_number: int | None = None,
) -> str:
    """Visualize a hashmap with key-value pairs.

    Args:
        title: Diagram title.
        hashmap: Key-value entries.
        highlights: {key: color_name}.
        annotations: Text annotations.
        step_number: Optional step number.
    """
    result = visualize_hashmap_diagram(
        title=title, hashmap=hashmap, highlights=highlights,
        annotations=annotations, step_number=step_number,
    )
    return json.dumps(result, indent=2)


@mcp.resource("palette://colors")
def get_color_palette() -> str:
    """Returns the available color palette for visualization tools."""
    return json.dumps(PALETTE, indent=2)


def main():
    """Run the MCP server."""
    logger.info("Starting Code Visualizer MCP Server...")
    mcp.run()


if __name__ == "__main__":
    main()
