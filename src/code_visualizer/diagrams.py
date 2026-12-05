"""High-level builders that turn data into interactive HTML visualizations.

``visualize_trace_diagram`` writes a multi-step player (the primary output). The
single-snapshot helpers wrap one data structure into a one-step trace so every
output shares the same renderer.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path
from typing import Any

from code_visualizer.renderer import get_html_output_path, render_trace_to_html, safe_filename

Result = dict[str, Any]


def _result(path: Path, step_count: int, kind: str) -> Result:
    return {
        "filepath": str(path),
        "step_count": step_count,
        "output_format": "html",
        "message": f"✅ {kind} visualization ({step_count} step{'s' * (step_count != 1)}) saved to {path}",
    }


def _str_keys(mapping: dict[Any, Any] | None) -> dict[str, Any]:
    return {str(k): v for k, v in (mapping or {}).items()}


def _snapshot(
    *,
    title: str,
    kind: str,
    structure: dict[str, Any],
    annotations: Iterable[str] | None,
    step_number: int | None,
    output_dir: str | Path | None,
) -> Result:
    """Render one data structure as a single-step trace."""
    annotations = list(annotations or [])
    steps = [
        {
            "description": " | ".join(annotations) if annotations else title,
            "data_structures": [structure],
        }
    ]
    path = render_trace_to_html(
        title=title,
        steps=steps,
        filepath=get_html_output_path(safe_filename(title, kind, step_number), output_dir),
    )
    return _result(path, 1, kind.capitalize())


def visualize_trace_diagram(
    title: str,
    steps: list[dict[str, Any]],
    output_dir: str | Path | None = None,
    code: str | None = None,
) -> Result:
    """Write every step of an algorithm into one interactive HTML player.

    Args:
        title: Trace title, e.g. ``"Two Sum — nums=[2,7,11,15], target=9"``.
        steps: Step snapshots (schema: docs/architecture.md#trace-schema).
        output_dir: Directory for the ``.html`` file (defaults to ``./output``).
        code: Optional solution source; a step's 1-based ``line`` is highlighted in it.
    """
    path = render_trace_to_html(
        title=title,
        steps=steps,
        filepath=get_html_output_path(safe_filename(title, "trace"), output_dir),
        code=code,
    )
    return _result(path, len(steps), "Trace")


def visualize_array_diagram(
    title: str,
    array: list[Any],
    highlights: dict[int, str] | None = None,
    pointers: dict[str, int] | None = None,
    annotations: list[str] | None = None,
    step_number: int | None = None,
    output_dir: str | Path | None = None,
) -> Result:
    """Visualize one array with highlighted cells and named index pointers."""
    return _snapshot(
        title=title,
        kind="array",
        annotations=annotations,
        step_number=step_number,
        output_dir=output_dir,
        structure={
            "type": "array",
            "label": "array",
            "data": array,
            "highlights": _str_keys(highlights),
            "pointers": pointers or {},
        },
    )


def visualize_hashmap_diagram(
    title: str,
    hashmap: dict[str, Any],
    highlights: dict[str, str] | None = None,
    annotations: list[str] | None = None,
    step_number: int | None = None,
    output_dir: str | Path | None = None,
) -> Result:
    """Visualize key-value entries of a hashmap."""
    return _snapshot(
        title=title,
        kind="hashmap",
        annotations=annotations,
        step_number=step_number,
        output_dir=output_dir,
        structure={"type": "hashmap", "label": "map", "data": hashmap, "highlights": _str_keys(highlights)},
    )


def visualize_linkedlist_diagram(
    title: str,
    nodes: list[Any],
    pointers: dict[str, int] | None = None,
    highlights: dict[int, str] | None = None,
    connections: Iterable[tuple[int, int] | list[int]] | None = None,
    annotations: list[str] | None = None,
    step_number: int | None = None,
    output_dir: str | Path | None = None,
) -> Result:
    """Visualize a linked list; ``connections`` adds extra links such as a cycle."""
    return _snapshot(
        title=title,
        kind="linkedlist",
        annotations=annotations,
        step_number=step_number,
        output_dir=output_dir,
        structure={
            "type": "linkedlist",
            "label": "head",
            "data": nodes,
            "pointers": pointers or {},
            "highlights": _str_keys(highlights),
            "connections": [list(c) for c in (connections or [])],
        },
    )


def visualize_tree_diagram(
    title: str,
    tree: dict[str, Any] | list[Any],
    highlights: dict[str, str] | None = None,
    current_node: str | None = None,
    annotations: list[str] | None = None,
    step_number: int | None = None,
    output_dir: str | Path | None = None,
) -> Result:
    """Visualize a binary tree (nested ``{val,left,right}`` or LeetCode level-order list)."""
    return _snapshot(
        title=title,
        kind="tree",
        annotations=annotations,
        step_number=step_number,
        output_dir=output_dir,
        structure={
            "type": "tree",
            "label": "root",
            "data": tree,
            "highlights": _str_keys(highlights),
            "current_node": current_node,
        },
    )


def visualize_graph_diagram(
    title: str,
    nodes: list[str],
    edges: list[dict[str, Any]],
    directed: bool = True,
    highlights: dict[str, str] | None = None,
    highlighted_edges: Iterable[tuple[str, str] | list[str]] | None = None,
    annotations: list[str] | None = None,
    step_number: int | None = None,
    output_dir: str | Path | None = None,
) -> Result:
    """Visualize a (weighted) graph with highlighted nodes and edges."""
    return _snapshot(
        title=title,
        kind="graph",
        annotations=annotations,
        step_number=step_number,
        output_dir=output_dir,
        structure={
            "type": "graph",
            "label": "graph",
            "nodes": nodes,
            "edges": edges,
            "directed": directed,
            "highlights": _str_keys(highlights),
            "highlighted_edges": [list(e) for e in (highlighted_edges or [])],
        },
    )
