"""Example: Generate diagrams from the CLI.

Usage:
    uv run python examples/generate_cli.py array --title "Two Sum" --data "2,7,11,15" --highlights "0:visited,1:found"
    uv run python examples/generate_cli.py tree --title "BST" --data '{"val":4,"left":{"val":2},"right":{"val":6}}'
    uv run python examples/generate_cli.py linkedlist --title "LL" --data "1,2,3,4,5"
"""

import argparse
import json

from code_visualizer.tools.visualize_array import visualize_array_diagram
from code_visualizer.tools.visualize_linkedlist import visualize_linkedlist_diagram
from code_visualizer.tools.visualize_tree import visualize_tree_diagram
from code_visualizer.tools.visualize_graph import visualize_graph_diagram


def parse_dict(s: str) -> dict:
    """Parse '0:visited,1:found' into {0: 'visited', 1: 'found'}."""
    if not s:
        return {}
    if s.startswith("{"):
        return json.loads(s)
    res = {}
    for item in s.split(","):
        if ":" in item:
            k, v = item.split(":", 1)
            k = int(k) if k.isdigit() else k
            res[k] = v
    return res


def main():
    parser = argparse.ArgumentParser(description="Generate interactive HTML algorithm visualizations from CLI")
    subparsers = parser.add_subparsers(dest="type", required=True)

    # Array
    arr_p = subparsers.add_parser("array", help="Generate array diagram")
    arr_p.add_argument("--title", default="Array Diagram")
    arr_p.add_argument("--data", required=True, help="Comma-separated values")
    arr_p.add_argument("--highlights", default="", help="e.g. '0:visited,1:found'")
    arr_p.add_argument("--pointers", default="", help="e.g. 'i:0,j:1'")

    # Tree
    tree_p = subparsers.add_parser("tree", help="Generate binary tree diagram")
    tree_p.add_argument("--title", default="Binary Tree")
    tree_p.add_argument("--data", required=True, help='JSON tree: {"val":1,"left":{"val":2}}')

    # Linked List
    ll_p = subparsers.add_parser("linkedlist", help="Generate linked list diagram")
    ll_p.add_argument("--title", default="Linked List")
    ll_p.add_argument("--data", required=True, help="Comma-separated values")
    ll_p.add_argument("--pointers", default="", help="e.g. 'slow:1,fast:3'")

    args = parser.parse_args()

    if args.type == "array":
        values = [int(x.strip()) if x.strip().lstrip("-").isdigit() else x.strip() for x in args.data.split(",")]
        res = visualize_array_diagram(
            title=args.title,
            array=values,
            highlights=parse_dict(args.highlights),
            pointers=parse_dict(args.pointers),
        )
        print(f"\n{res['message']}\n")

    elif args.type == "tree":
        res = visualize_tree_diagram(title=args.title, tree=json.loads(args.data))
        print(f"\n{res['message']}\n")

    elif args.type == "linkedlist":
        nodes = [int(x.strip()) if x.strip().lstrip("-").isdigit() else x.strip() for x in args.data.split(",")]
        res = visualize_linkedlist_diagram(
            title=args.title,
            nodes=nodes,
            pointers=parse_dict(getattr(args, "pointers", "")),
        )
        print(f"\n{res['message']}\n")


if __name__ == "__main__":
    main()
