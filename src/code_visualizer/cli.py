"""``codeviz`` command-line interface.

Examples::

    codeviz trace my_trace.json            # trace JSON (as produced by the extension / an LLM)
    codeviz array 2,7,11,15 --highlights 0:visited,1:found --pointers i:1
    codeviz tree "[3,9,20,null,null,15,7]"
    codeviz linkedlist 1,2,3,4,5 --pointers slow:1,fast:3
"""

from __future__ import annotations

import argparse
import json
import sys
import webbrowser
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from code_visualizer import __version__
from code_visualizer.diagrams import (
    visualize_array_diagram,
    visualize_linkedlist_diagram,
    visualize_trace_diagram,
    visualize_tree_diagram,
)


def _scalar(token: str) -> Any:
    token = token.strip()
    try:
        return json.loads(token)
    except json.JSONDecodeError:
        return token


def parse_values(text: str) -> list[Any]:
    """Parse ``"1,2,x"`` or a JSON list into a list of values."""
    text = text.strip()
    if text.startswith("["):
        return json.loads(text)
    return [_scalar(t) for t in text.split(",") if t.strip()] if text else []


def parse_mapping(text: str, int_values: bool = False) -> dict[str, Any]:
    """Parse ``"0:visited,1:found"`` or a JSON object into a dict."""
    text = (text or "").strip()
    if not text:
        return {}
    if text.startswith("{"):
        return json.loads(text)
    out: dict[str, Any] = {}
    for item in text.split(","):
        if ":" not in item:
            raise argparse.ArgumentTypeError(f"expected key:value, got {item!r}")
        key, value = (part.strip() for part in item.split(":", 1))
        out[key] = int(value) if int_values else value
    return out


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="codeviz", description="Generate interactive HTML algorithm visualizations.")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("-o", "--output-dir", help="directory for the generated .html (default: ./output)")
    common.add_argument("--title", help="title shown above the visualization")
    common.add_argument("--open", action="store_true", help="open the result in the default browser")

    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("trace", parents=[common], help="render a multi-step trace JSON file")
    p.add_argument("file", help='trace JSON: {"title", "code"?, "steps": [...]} ("-" for stdin)')

    p = sub.add_parser("array", parents=[common], help="render one array snapshot")
    p.add_argument("values", help="comma-separated values or a JSON list")
    p.add_argument("--highlights", default="", help="index:state pairs, e.g. 0:visited,1:found")
    p.add_argument("--pointers", default="", help="name:index pairs, e.g. l:0,r:3")

    p = sub.add_parser("tree", parents=[common], help="render a binary tree")
    p.add_argument("tree", help='level-order list "[3,9,20,null,null,15,7]" or nested {"val",...} JSON')
    p.add_argument("--highlights", default="", help="position:state pairs, e.g. 0:current")

    p = sub.add_parser("linkedlist", parents=[common], help="render a linked list")
    p.add_argument("values", help="comma-separated node values or a JSON list")
    p.add_argument("--pointers", default="", help="name:index pairs, e.g. slow:1,fast:3")
    p.add_argument("--cycle-to", type=int, help="index the tail links back to")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    out = args.output_dir

    if args.command == "trace":
        raw = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8")
        data = json.loads(raw)
        if isinstance(data, list):
            data = {"steps": data}
        result = visualize_trace_diagram(
            title=args.title or data.get("title") or "Algorithm Trace",
            steps=data.get("steps", []),
            code=data.get("code"),
            output_dir=out,
        )
    elif args.command == "array":
        result = visualize_array_diagram(
            title=args.title or "Array",
            array=parse_values(args.values),
            highlights=parse_mapping(args.highlights),
            pointers=parse_mapping(args.pointers, int_values=True),
            output_dir=out,
        )
    elif args.command == "tree":
        result = visualize_tree_diagram(
            title=args.title or "Binary Tree",
            tree=json.loads(args.tree),
            highlights=parse_mapping(args.highlights),
            output_dir=out,
        )
    else:
        values = parse_values(args.values)
        cycle = [(len(values) - 1, args.cycle_to)] if args.cycle_to is not None and values else None
        result = visualize_linkedlist_diagram(
            title=args.title or "Linked List",
            nodes=values,
            pointers=parse_mapping(args.pointers, int_values=True),
            connections=cycle,
            output_dir=out,
        )

    print(result["message"])
    if args.open:
        webbrowser.open(Path(result["filepath"]).as_uri())
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
