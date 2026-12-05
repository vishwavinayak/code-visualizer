"""Code Visualizer: interactive step-by-step visualizations of algorithm execution."""

from code_visualizer.diagrams import (
    visualize_array_diagram,
    visualize_graph_diagram,
    visualize_hashmap_diagram,
    visualize_linkedlist_diagram,
    visualize_trace_diagram,
    visualize_tree_diagram,
)
from code_visualizer.renderer import render_trace_html, render_trace_to_html

__version__ = "0.2.0"

__all__ = [
    "__version__",
    "render_trace_html",
    "render_trace_to_html",
    "visualize_array_diagram",
    "visualize_graph_diagram",
    "visualize_hashmap_diagram",
    "visualize_linkedlist_diagram",
    "visualize_trace_diagram",
    "visualize_tree_diagram",
]
