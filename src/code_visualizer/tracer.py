"""Trace a LeetCode Python solution by running it.

``trace_solution(code, test_input)`` runs ``Solution().<method>(...)`` on the input under
``sys.settrace`` and records the real state after every executed line. Each snapshot
is mapped onto the visualizer's trace schema (see docs/architecture.md):

* ints, strings, floats and booleans become ``variables``;
* lists become arrays (``matrix`` for lists of lists, ``heap`` when used with heapq,
  ``stack`` when the name says so), deques become queues, dicts hashmaps, sets sets;
* ``ListNode`` chains become linked lists and ``TreeNode`` trees level-order lists, with
  every variable that refers to one of their nodes drawn as a pointer;
* an int used as a subscript (``nums[r]``) is drawn as a pointer into that array.

The module is pure standard library and does not import the rest of the package, so
the browser extension runs this same file in Pyodide.
"""

from __future__ import annotations

import ast
import builtins
import collections
import inspect
import io
import json
import math
import re
import sys
import time
from collections.abc import Callable
from typing import Any

__all__ = ["TraceError", "trace_solution", "parse_test_input"]

FILENAME = "<solution>"
MAX_NODES = 255
MAX_ITEMS = 200
RAW_STEP_CAP = 4000


class TraceError(Exception):
    """The solution could not be traced: bad code, bad input, or a limit was hit."""


# ---------------------------------------------------------------------------
# LeetCode's environment
# ---------------------------------------------------------------------------

PRELUDE = """
from typing import *
from collections import *
from heapq import *
from bisect import *
from itertools import *
from functools import *
from math import *
import collections, heapq, bisect, itertools, functools, math, string, re, operator

class ListNode:
    def __init__(self, val=0, next=None):
        self.val = val
        self.next = next
    def __repr__(self):
        return f"ListNode({self.val})"

class TreeNode:
    def __init__(self, val=0, left=None, right=None):
        self.val = val
        self.left = left
        self.right = right
    def __repr__(self):
        return f"TreeNode({self.val})"
"""


def _is_list_node(v: Any) -> bool:
    return hasattr(v, "val") and hasattr(v, "next") and not isinstance(v, type)


def _is_tree_node(v: Any) -> bool:
    return hasattr(v, "val") and hasattr(v, "left") and hasattr(v, "right") and not isinstance(v, type)


def _is_node(v: Any) -> bool:
    return _is_list_node(v) or _is_tree_node(v)


# ---------------------------------------------------------------------------
# Input parsing: "nums = [2,7,11,15], target = 9"
# ---------------------------------------------------------------------------


def _split_top_level(text: str, seps: str = ",") -> list[str]:
    parts, depth, quote, buf = [], 0, "", []
    i = 0
    while i < len(text):
        ch = text[i]
        if quote:
            buf.append(ch)
            if ch == "\\" and i + 1 < len(text):
                buf.append(text[i + 1])
                i += 1
            elif ch == quote:
                quote = ""
        elif ch in "\"'":
            quote = ch
            buf.append(ch)
        elif ch in "[{(":
            depth += 1
            buf.append(ch)
        elif ch in "]})":
            depth -= 1
            buf.append(ch)
        elif ch in seps and depth == 0:
            parts.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
        i += 1
    parts.append("".join(buf))
    return [p.strip() for p in parts if p.strip()]


def _parse_value(text: str) -> Any:
    text = text.strip()
    try:
        return json.loads(text)
    except ValueError:
        pass
    try:
        return ast.literal_eval(
            re.sub(r"\bnull\b", "None", re.sub(r"\btrue\b", "True", re.sub(r"\bfalse\b", "False", text)))
        )
    except (ValueError, SyntaxError) as err:
        raise TraceError(f"Could not read the input value {text!r}.") from err


_NAMED = re.compile(r"^([A-Za-z_]\w*)\s*=\s*(.*)$", re.S)


def parse_test_input(text: str) -> tuple[list[tuple[str | None, Any]], str]:
    """Parse LeetCode test input into ``[(name or None, value), ...]``.

    Accepts the description format (``nums = [2,7], target = 9``), the console's raw
    format (one value per line) and plain comma-separated values.
    """
    text = (text or "").strip()
    if not text:
        return [], ""
    seps = "," if _NAMED.match(text) or "\n" not in text else ",\n"
    merged: list[str] = []
    for part in _split_top_level(text, seps):
        if merged and not _NAMED.match(part) and _NAMED.match(merged[0]):
            merged[-1] += ", " + part  # a value that itself contained a top-level comma
        else:
            merged.append(part)
    out = []
    for part in merged:
        m = _NAMED.match(part)
        out.append((m.group(1), _parse_value(m.group(2))) if m else (None, _parse_value(part)))
    return out, text


def _build_linked_list(ns: dict, values: Any, pos: int | None = None) -> Any:
    if values is None:
        return None
    nodes = [ns["ListNode"](v) for v in values]
    for a, b in zip(nodes, nodes[1:], strict=False):
        a.next = b
    if nodes and pos is not None and 0 <= pos < len(nodes):
        nodes[-1].next = nodes[pos]
    return nodes[0] if nodes else None


def _build_tree(ns: dict, values: Any) -> Any:
    if not values or values[0] is None:
        return None
    make = ns["TreeNode"]
    root = make(values[0])
    queue, i = collections.deque([root]), 1
    while queue and i < len(values):
        node = queue.popleft()
        for side in ("left", "right"):
            if i < len(values) and values[i] is not None:
                child = make(values[i])
                setattr(node, side, child)
                queue.append(child)
            i += 1
    return root


def _convert_arg(ns: dict, annotation: Any, value: Any, extras: dict) -> Any:
    ann = annotation if isinstance(annotation, str) else repr(annotation)
    many = bool(re.search(r"\b[Ll]ist\[\s*(typing\.)?(Optional\[)?\s*(\w+\.)?(ListNode|TreeNode)", ann))
    if "ListNode" in ann:
        if many:
            return [_build_linked_list(ns, v) for v in value or []]
        return _build_linked_list(ns, value, extras.get("pos"))
    if "TreeNode" in ann:
        if many:
            return [_build_tree(ns, v) for v in value or []]
        return _build_tree(ns, value)
    return value


# ---------------------------------------------------------------------------
# Static facts about the code: which ints index which containers, heaps, lines
# ---------------------------------------------------------------------------


class _CodeFacts:
    def __init__(self, tree: ast.AST, lines: list[str]):
        self.lines = lines
        self.index_pairs: set[tuple[str, str]] = set()  # (container, index var)
        self.matrix_pairs: set[tuple[str, str, str]] = set()  # (grid, row var, col var)
        self.line_subscripts: dict[int, set[tuple[str, str]]] = collections.defaultdict(set)
        self.heaps: set[str] = set()
        self.subscripted: set[str] = set()
        self.loop_pairs: set[tuple[str, str]] = set()  # (container, loop index var)
        for node in ast.walk(tree):
            if isinstance(node, ast.For):
                self._loop(node)
            if isinstance(node, ast.Subscript):
                self._subscript(node)
            elif isinstance(node, ast.Call):
                fn = node.func
                name = fn.attr if isinstance(fn, ast.Attribute) else getattr(fn, "id", "")
                if name in ("heappush", "heappop", "heapify", "heappushpop", "heapreplace") and node.args:
                    if isinstance(node.args[0], ast.Name):
                        self.heaps.add(node.args[0].id)

    def _loop(self, node: ast.For) -> None:
        """`for i, x in enumerate(nums)` and `for i in range(len(nums))` make i an index into nums."""
        it, target = node.iter, node.target
        if not isinstance(it, ast.Call) or not isinstance(it.func, ast.Name) or not it.args:
            return
        if it.func.id == "enumerate" and isinstance(it.args[0], ast.Name):
            if isinstance(target, ast.Tuple) and target.elts and isinstance(target.elts[0], ast.Name):
                self.loop_pairs.add((it.args[0].id, target.elts[0].id))
        elif it.func.id == "range" and isinstance(target, ast.Name):
            for arg in it.args:
                for n in ast.walk(arg):
                    if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "len" and n.args:
                        if isinstance(n.args[0], ast.Name):
                            self.loop_pairs.add((n.args[0].id, target.id))

    def _subscript(self, node: ast.Subscript) -> None:
        inner = node.value
        if isinstance(inner, ast.Subscript) and isinstance(inner.value, ast.Name):
            rows = [n.id for n in ast.walk(inner.slice) if isinstance(n, ast.Name)]
            cols = [n.id for n in ast.walk(node.slice) if isinstance(n, ast.Name)]
            if len(rows) == 1 and len(cols) == 1:
                self.matrix_pairs.add((inner.value.id, rows[0], cols[0]))
        if isinstance(inner, ast.Name):
            self.subscripted.add(inner.id)
            for n in ast.walk(node.slice):
                if isinstance(n, ast.Name):
                    self.index_pairs.add((inner.id, n.id))
                    for line in range(node.lineno, (node.end_lineno or node.lineno) + 1):
                        self.line_subscripts[line].add((inner.id, n.id))

    def source(self, line: int) -> str:
        return self.lines[line - 1].strip() if 0 < line <= len(self.lines) else ""

    def indent(self, line: int) -> int:
        text = self.lines[line - 1] if 0 < line <= len(self.lines) else ""
        return len(text) - len(text.lstrip())


# ---------------------------------------------------------------------------
# Turning live objects into JSON values and data structures
# ---------------------------------------------------------------------------


def _plain(v: Any, depth: int = 0) -> Any:
    if v is None or isinstance(v, (bool, int, str)):
        return v
    if isinstance(v, float):
        if math.isinf(v):
            return "inf" if v > 0 else "-inf"
        return "nan" if math.isnan(v) else v
    if _is_node(v):
        return _plain(v.val, depth + 1)
    if depth > 3:
        return "…"
    if isinstance(v, (list, tuple, collections.deque)):
        return [_plain(x, depth + 1) for x in list(v)[:MAX_ITEMS]]
    if isinstance(v, (set, frozenset)):
        items = [_plain(x, depth + 1) for x in v]
        try:
            items.sort()
        except TypeError:
            pass
        return items[:MAX_ITEMS]
    if isinstance(v, dict):
        return {_key(k): _plain(x, depth + 1) for k, x in list(v.items())[:MAX_ITEMS]}
    text = repr(v)
    return text if len(text) <= 60 else text[:59] + "…"


def _result(v: Any) -> Any:
    """A return value as LeetCode prints it: lists and trees as their value lists."""
    if _is_list_node(v):
        return [_plain(n.val) for n in _chain(v)[0]]
    if _is_tree_node(v):
        return [None if n is None else _plain(n.val) for n in _level_order(v)]
    return _plain(v)


def _key(k: Any) -> str:
    if isinstance(k, str):
        return k
    if isinstance(k, tuple):
        return "(" + ", ".join(str(_plain(x)) for x in k) + ")"
    return str(_plain(k))


def _chain(node: Any) -> tuple[list[Any], int | None]:
    """Nodes from `node` along .next, and the index the tail links back to (a cycle)."""
    seen: dict[int, int] = {}
    out: list[Any] = []
    while node is not None and len(out) < MAX_NODES:
        if id(node) in seen:
            return out, seen[id(node)]
        seen[id(node)] = len(out)
        out.append(node)
        node = getattr(node, "next", None)
    return out, None


def _level_order(root: Any) -> list[Any]:
    """LeetCode level-order positions: nodes and None placeholders, trailing None cut."""
    out: list[Any] = []
    queue = collections.deque([root])
    seen: set[int] = set()
    while queue and len(out) < MAX_NODES:
        node = queue.popleft()
        if node is None or id(node) in seen:
            out.append(None)
            continue
        seen.add(id(node))
        out.append(node)
        queue.append(getattr(node, "left", None))
        queue.append(getattr(node, "right", None))
    while out and out[-1] is None:
        out.pop()
    return out


_SKIP_TYPES = (type(sys), type(len), type(lambda: 0), type)


def _snapshot(frames: list[Any], facts: _CodeFacts, line: int, memory: dict | None = None) -> dict:
    """State of the user frames (outermost first) as {variables, data_structures}.

    `memory` carries node-structure names between snapshots, so a list keeps its name
    while the variable it is named after still points into it.
    """
    memory = memory if memory is not None else {}
    current = frames[-1]
    bound: dict[str, Any] = {}  # name -> value, inner frames shadow outer ones
    order: list[str] = []
    node_bindings: list[tuple[str, Any]] = []  # outer first: the outer name labels a structure
    for depth, frame in enumerate(frames):
        for name, value in frame.f_locals.items():
            if name == "self" or name.startswith("__") or isinstance(value, _SKIP_TYPES):
                continue
            if type(value).__name__ == "Solution":
                continue
            if _is_node(value):
                node_bindings.append((name, value))
            # scalars only from the frame being executed; containers from all of them
            if depth < len(frames) - 1 and (value is None or isinstance(value, (bool, int, float, str))):
                continue
            if name not in bound:
                order.append(name)
            bound[name] = value

    variables: dict[str, Any] = {}
    structures: list[dict] = []
    ints = {n: v for n, v in current.f_locals.items() if isinstance(v, int) and not isinstance(v, bool)}

    # --- node structures (linked lists and trees) ---------------------------------
    roots: list[tuple[str, Any]] = []
    members: dict[int, set[int]] = {}
    for _name, node in node_bindings:
        if id(node) not in members:
            if _is_list_node(node):
                members[id(node)] = {id(n) for n in _chain(node)[0]}
            else:
                members[id(node)] = {id(n) for n in _level_order(node) if n is not None}
    for name, node in node_bindings:
        inside_other = any(
            id(node) in members[id(other)] and other is not node and id(other) not in members[id(node)]
            for _, other in node_bindings
        )
        if not inside_other and all(r is not node for _, r in roots):
            # mutual reachability (a cycle): keep the first binding only
            if any(id(node) in members[id(r)] for _, r in roots):
                continue
            roots.append((name, node))

    innermost: dict[str, Any] = {}
    for name, node in node_bindings:
        innermost[name] = node  # later (inner) frames win
    for name, value in current.f_locals.items():
        if value is None and name in innermost:
            innermost[name] = None
    previous: list[tuple[str, set[int]]] = memory.get("nodes", [])
    used: set[str] = set()
    named: list[tuple[str, set[int]]] = []
    for root_name, root in roots:
        ids = members[id(root)]
        label = root_name
        best = max(previous, key=lambda p: len(p[1] & ids), default=None)
        if best and best[1] & ids and best[0] not in used:
            holder = innermost.get(best[0], "absent")
            if holder == "absent" or (holder is not None and id(holder) in ids):
                label = best[0]
        if label in used:
            label = root_name if root_name not in used else f"{root_name}#{len(used)}"
        used.add(label)
        named.append((label, ids))
        if _is_list_node(root):
            nodes, cycle = _chain(root)
            ds: dict[str, Any] = {"type": "linkedlist", "label": label, "data": [_plain(n.val) for n in nodes]}
            if cycle is not None:
                ds["connections"] = [[len(nodes) - 1, cycle]]
        else:
            nodes = _level_order(root)
            ds = {"type": "tree", "label": label, "data": [None if n is None else _plain(n.val) for n in nodes]}
        index = {id(n): i for i, n in enumerate(nodes) if n is not None}
        pointers: dict[str, int] = {}
        highlights: dict[str, str] = {}
        for name, node in innermost.items():
            if node is not None and id(node) in index and not (name == label and index[id(node)] == 0):
                pointers[name] = index[id(node)]
        for name, idx in pointers.items():
            if name in current.f_locals:
                highlights[str(idx)] = "current"
        ds["pointers"] = pointers
        ds["highlights"] = highlights
        structures.append(ds)
    memory["nodes"] = named
    claimed = {name for name, node in node_bindings}

    # --- everything else ------------------------------------------------------------
    for name in order:
        if name in claimed:
            continue
        value = bound[name]
        ds = _container(name, value, facts, ints, line, current)
        if ds is not None:
            structures.append(ds)
        elif value is None or isinstance(value, (bool, int, float, str, tuple)):
            variables[name] = _plain(value)
        else:
            variables[name] = _plain(value)
    for name, value in current.f_locals.items():
        if name in claimed and value is None:
            variables[name] = None
    return {"variables": variables, "data_structures": structures}


def _container(name: str, value: Any, facts: _CodeFacts, ints: dict, line: int, frame: Any) -> dict | None:
    if isinstance(value, dict):
        return {"type": "hashmap", "label": name, "data": _plain(value), "highlights": {}}
    if isinstance(value, (set, frozenset)):
        return {"type": "set", "label": name, "data": _plain(value), "highlights": {}}
    if isinstance(value, str):
        if name not in facts.subscripted or not 1 < len(value) <= 80:
            return None
        data: list[Any] = list(value)
        kind = "array"
    elif isinstance(value, collections.deque):
        data, kind = _plain(value), "queue"
    elif isinstance(value, list):
        rows = value and all(isinstance(r, list) for r in value) and value[0]
        if (
            rows
            and len({len(r) for r in value}) == 1
            and all(not isinstance(x, (list, dict)) for r in value for x in r)
        ):
            return _matrix(name, value, facts, ints, line)
        data = _plain(value)
        if name in facts.heaps:
            kind = "heap"
        elif re.search(r"stack|stk|^st$", name, re.I):
            kind = "stack"
        else:
            kind = "array"
    else:
        return None
    pointers: dict[str, int] = {}
    highlights: dict[str, str] = {}
    if kind in ("array", "stack"):
        for container, var in facts.index_pairs | facts.loop_pairs:
            if container == name and var in ints and -1 <= ints[var] <= len(data):
                pointers[var] = ints[var]
        for container, var in facts.loop_pairs:
            if container == name and var in ints and 0 <= ints[var] < len(data):
                highlights[str(ints[var])] = "current"
        for container, var in facts.line_subscripts.get(line, ()):
            if container == name and var in ints and 0 <= ints[var] < len(data):
                highlights[str(ints[var])] = "current"
    return {"type": kind, "label": name, "data": data, "pointers": pointers, "highlights": highlights}


def _matrix(name: str, value: list, facts: _CodeFacts, ints: dict, line: int) -> dict:
    pointers: dict[str, list[int]] = {}
    highlights: dict[str, str] = {}
    for grid, r, c in facts.matrix_pairs:
        if grid == name and r in ints and c in ints:
            rr, cc = ints[r], ints[c]
            if 0 <= rr < len(value) and 0 <= cc < len(value[rr]):
                pointers[f"{r},{c}"] = [rr, cc]
                highlights[f"{rr},{cc}"] = "current"
    return {"type": "matrix", "label": name, "data": _plain(value), "pointers": pointers, "highlights": highlights}


# ---------------------------------------------------------------------------
# Describing what changed between two steps
# ---------------------------------------------------------------------------


def _fmt(v: Any) -> str:
    if v is None:
        return "None"
    text = json.dumps(v, ensure_ascii=False) if not isinstance(v, str) else repr(v)
    return text if len(text) <= 40 else text[:39] + "…"


def _describe_changes(prev: dict | None, cur: dict, variables: bool = True) -> list[str]:
    out: list[str] = []
    pv = (prev or {}).get("variables", {})
    for name, value in cur["variables"].items():
        if variables and (name not in pv or pv[name] != value):
            out.append(f"{name} = {_fmt(value)}")
    before = {d["label"]: d for d in (prev or {}).get("data_structures", [])}
    for ds in cur["data_structures"]:
        old = before.get(ds["label"])
        label, data = ds["label"], ds["data"]
        if old is None:
            if prev is not None:
                out.append(f"{label} = {_fmt(data)}")
            continue
        if old.get("pointers") != ds.get("pointers") and ds["type"] in ("linkedlist", "tree"):
            for p, idx in ds.get("pointers", {}).items():
                was = old.get("pointers", {}).get(p)
                moved = was is None or not 0 <= was < len(old["data"]) or old["data"][was] != data[idx]
                if moved and 0 <= idx < len(data):
                    out.append(f"{p} → {_fmt(data[idx])}")
        if old["data"] == data and old.get("connections") == ds.get("connections"):
            continue
        out.append(_container_change(ds["type"], label, old["data"], data))
    return [c for c in out if c]


def _container_change(kind: str, label: str, a: Any, b: Any) -> str:
    if isinstance(a, dict) and isinstance(b, dict):
        added = [k for k in b if k not in a]
        changed = [k for k in b if k in a and a[k] != b[k]]
        removed = [k for k in a if k not in b]
        parts = [f"{label}[{k}] = {_fmt(b[k])}" for k in added + changed][:3]
        parts += [f"del {label}[{k}]" for k in removed][:2]
        return ", ".join(parts)
    if kind == "set" and isinstance(a, list) and isinstance(b, list):
        added = [x for x in b if x not in a]
        removed = [x for x in a if x not in b]
        parts = [f"{label}.add({_fmt(x)})" for x in added][:3] + [f"{label}.remove({_fmt(x)})" for x in removed][:2]
        return ", ".join(parts)
    if kind == "matrix" and isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        cells = [
            (r, c)
            for r in range(len(b))
            if isinstance(a[r], list) and isinstance(b[r], list) and len(a[r]) == len(b[r])
            for c in range(len(b[r]))
            if a[r][c] != b[r][c]
        ]
        if 0 < len(cells) <= 3:
            return ", ".join(f"{label}[{r}][{c}] = {_fmt(b[r][c])}" for r, c in cells)
    if kind == "linkedlist":
        return f"{label}: {' → '.join(_fmt(x) for x in b[:8])}{' → …' if len(b) > 8 else ''}"
    if kind == "tree":
        return f"{label} is now {_fmt(b)}"
    if isinstance(a, list) and isinstance(b, list):
        if len(b) == len(a) + 1 and b[: len(a)] == a:
            return f"{label}.append({_fmt(b[-1])})"
        if len(b) == len(a) + 1 and b[1:] == a:
            return f"{label}.appendleft({_fmt(b[0])})"
        if len(b) + 1 == len(a) and a[: len(b)] == b:
            return f"{label}.pop() → {_fmt(a[-1])}"
        if len(b) + 1 == len(a) and a[1:] == b:
            return f"{label}.popleft() → {_fmt(a[0])}"
        if len(a) == len(b):
            diffs = [i for i in range(len(a)) if a[i] != b[i]]
            if diffs and len(diffs) <= 3:
                return ", ".join(f"{label}[{i}] = {_fmt(b[i])}" for i in diffs)
    return f"{label} = {_fmt(b)}"


# ---------------------------------------------------------------------------
# Running under sys.settrace
# ---------------------------------------------------------------------------


class _Recorder:
    def __init__(self, facts: _CodeFacts, max_events: int, time_limit: float):
        self.facts = facts
        self.raw: list[dict] = []
        self.pending: dict[int, int] = {}
        self.events = 0
        self.max_events = max_events
        self.deadline = time.monotonic() + time_limit
        self.truncated = False
        self.entry: Any = None
        self.memory: dict = {}

    def _frames(self, frame: Any) -> list[Any]:
        out = []
        while frame is not None:
            if frame.f_code.co_filename == FILENAME and not frame.f_code.co_name.startswith("<"):
                out.append(frame)
            frame = frame.f_back
        return out[::-1]

    def _record(self, frame: Any, line: int, kind: str, note: str = "", **extra: Any) -> None:
        if len(self.raw) >= RAW_STEP_CAP and kind != "return_entry":
            self.truncated = True
            return
        snap = _snapshot(self._frames(frame), self.facts, line, self.memory)
        self.raw.append({"line": line, "kind": kind, "note": note, "snap": snap, **extra})

    def tracer(self, frame: Any, event: str, arg: Any) -> Callable | None:
        # Comprehensions, generator expressions and lambdas run as one step of their line.
        if frame.f_code.co_filename != FILENAME or frame.f_code.co_name.startswith("<"):
            return None
        self.events += 1
        if self.events > self.max_events or time.monotonic() > self.deadline:
            raise TraceError(
                f"Stopped after {self.events:,} executed lines. The solution may loop forever on this input,"
                " or the input is too large to step through."
            )
        key = id(frame)
        if event == "call":
            if self.entry is None:
                self.entry = frame
                self._record(frame, frame.f_code.co_firstlineno, "start")
            else:
                args = inspect.getargvalues(frame)
                shown = ", ".join(f"{a}={_fmt(_plain(args.locals.get(a)))}" for a in args.args if a != "self")
                depth = len(self._frames(frame))
                self._record(
                    frame, frame.f_code.co_firstlineno, "call", f"Call {frame.f_code.co_name}({shown}), depth {depth}."
                )
            return self.tracer
        if event == "line":
            prev = self.pending.get(key)
            if prev is not None:
                self._record(frame, prev, "line", self._branch_note(prev, frame.f_lineno))
            self.pending[key] = frame.f_lineno
        elif event == "return":
            prev = self.pending.pop(key, frame.f_lineno)
            value = _result(arg)
            if frame is self.entry:
                self._record(frame, prev, "return_entry", f"Return {_fmt(value)}.", value=value)
            else:
                self._record(frame, prev, "return", f"{frame.f_code.co_name} returns {_fmt(value)}.")
        return self.tracer

    def _branch_note(self, line: int, next_line: int) -> str:
        src = self.facts.source(line)
        m = re.match(r"(if|elif|while)\s+(.*?):\s*$", src)
        if m:
            inside = next_line > line and self.facts.indent(next_line) > self.facts.indent(line)
            word = "true" if inside else "false"
            if m.group(1) == "while" and not inside:
                return f"{m.group(2)} is false: the loop ends."
            return f"{m.group(2)} is {word}."
        m = re.match(r"for\s+(.*?)\s+in\s+(.*?):\s*$", src)
        if m and not (next_line > line and self.facts.indent(next_line) > self.facts.indent(line)):
            return f"The loop over {m.group(2)} ends."
        return ""


def _data(step: dict) -> list:
    return [(d["label"], d["data"]) for d in step["snap"]["data_structures"]]


def _select(raw: list[dict], facts: _CodeFacts, max_steps: int) -> list[dict]:
    if len(raw) <= max_steps:
        return raw
    keep_kinds = {"start", "return_entry", "error"}

    def thin(steps: list[dict]) -> list[dict]:
        return [
            s
            for i, s in enumerate(steps)
            if s["kind"] in keep_kinds or i == 0 or s["snap"] != steps[i - 1]["snap"] or s["note"]
        ]

    steps = thin(raw)
    if len(steps) > max_steps:
        loops = {i + 1 for i, text in enumerate(facts.lines) if re.match(r"\s*(for|while)\b", text)}
        steps = [
            s
            for i, s in enumerate(steps)
            if s["kind"] in keep_kinds
            or s["kind"] == "call"
            or s["line"] in loops
            or (i and _data(s) != _data(steps[i - 1]))
        ]
    if len(steps) > max_steps:
        fixed = [s for s in steps if s["kind"] in keep_kinds]
        rest = [s for s in steps if s["kind"] not in keep_kinds]
        room = max(max_steps - len(fixed), 1)
        stride = len(rest) / room
        picked = {id(rest[int(i * stride)]) for i in range(room)} if rest else set()
        steps = [s for s in steps if s["kind"] in keep_kinds or id(s) in picked]
    return steps


def _method(solution_cls: type, names: list[str | None], wanted: str | None) -> tuple[str, Callable]:
    candidates = [(n, f) for n, f in vars(solution_cls).items() if callable(f) and not n.startswith("_")]
    if wanted:
        for n, f in candidates:
            if n == wanted:
                return n, f
        raise TraceError(f"class Solution has no method {wanted!r}.")
    if not candidates:
        raise TraceError("class Solution has no public method to call.")
    given = {n for n in names if n}

    def score(item: tuple[str, Callable]) -> int:
        params = [p for p in inspect.signature(item[1]).parameters if p != "self"]
        return len(given & set(params)) * 10 - abs(len(params) - len(names))

    return max(candidates, key=score)


def trace_solution(
    code: str,
    test_input: str,
    *,
    method: str | None = None,
    title: str | None = None,
    max_steps: int = 80,
    max_events: int = 200_000,
    time_limit: float = 10.0,
) -> dict:
    """Run ``Solution().<method>`` on ``test_input`` and return a visualizer trace."""
    code = code.expandtabs(4).rstrip() + "\n"
    try:
        tree = ast.parse(code, FILENAME)
    except SyntaxError as err:
        raise TraceError(f"Syntax error on line {err.lineno}: {err.msg}.") from err
    facts = _CodeFacts(tree, code.split("\n"))

    ns: dict[str, Any] = {"__name__": "__solution__", "__builtins__": builtins}
    exec(compile(PRELUDE, "<prelude>", "exec"), ns)
    try:
        exec(compile(code, FILENAME, "exec"), ns)
    except Exception as err:
        raise TraceError(f"The code failed to load: {type(err).__name__}: {err}") from err
    solution_cls = ns.get("Solution")
    if not isinstance(solution_cls, type):
        raise TraceError("No class Solution found. Paste the whole LeetCode solution class.")

    given, input_text = parse_test_input(test_input)
    name, fn = _method(solution_cls, [n for n, _ in given], method)
    params = [p for p in inspect.signature(fn).parameters.values() if p.name != "self"]
    by_name = {n: v for n, v in given if n}
    if by_name and not set(by_name) & {p.name for p in params} and "pos" not in by_name:
        given = [(None, v) for _, v in given]  # names that match nothing: go by position
        by_name = {}
    extras = {n: v for n, v in by_name.items() if n not in {p.name for p in params}}
    positional = [v for n, v in given if not n]
    args = []
    for p in params:
        if p.name in by_name:
            raw = by_name[p.name]
        elif positional:
            raw = positional.pop(0)
        elif p.default is not inspect.Parameter.empty:
            raw = p.default
        else:
            raise TraceError(f"The input has no value for {p.name!r}. Write it as {p.name} = ...")
        args.append(_convert_arg(ns, p.annotation, raw, extras))

    recorder = _Recorder(facts, max_events, time_limit)
    error: str | None = None
    result: Any = None
    stdout, old_stdout = io.StringIO(), sys.stdout
    old_trace = sys.gettrace()
    sys.stdout = stdout
    sys.settrace(recorder.tracer)
    try:
        result = getattr(solution_cls(), name)(*args)
    except TraceError:
        raise
    except Exception as err:  # the solution itself raised
        error = f"{type(err).__name__}: {err}"
        tb = err.__traceback__
        line = None
        while tb is not None:
            if tb.tb_frame.f_code.co_filename == FILENAME:
                line = tb.tb_lineno
            tb = tb.tb_next
        last = recorder.raw[-1] if recorder.raw else {"snap": {"variables": {}, "data_structures": []}}
        recorder.raw.append({"line": line or 1, "kind": "error", "note": f"Error: {error}", "snap": last["snap"]})
    finally:
        sys.settrace(old_trace)
        sys.stdout = old_stdout

    steps_raw = _select(recorder.raw, facts, max_steps)
    steps: list[dict] = []
    prev_snap: dict | None = None
    prev_index = -1
    index_of = {id(s): i for i, s in enumerate(recorder.raw)}
    for s in steps_raw:
        snap = json.loads(json.dumps(s["snap"]))
        kind = s["kind"]
        if kind == "start":
            text = f"Call {name}({input_text})." if len(input_text) <= 120 else f"Call {name}."
        else:
            changes = _describe_changes(prev_snap, snap, variables=kind != "call")
            if kind == "call":
                changes = [c for c in changes if "→" not in c or "[" in c]
            parts = [s["note"]] if s["note"] and kind in ("call", "error") else []
            if changes:
                parts.append(", ".join(changes[:4]) + ("." if not changes[-1].endswith(".") else ""))
            if s["note"] and kind not in ("call", "error"):
                parts.append(s["note"])
            if not parts:
                parts.append(facts.source(s["line"]) or "…")
            skipped = index_of[id(s)] - prev_index - 1
            text = " ".join(parts)
            if skipped > 1:
                text += f" ({skipped} lines since the last step.)"
        if kind == "return_entry":
            snap["variables"]["return"] = s.get("value")
            for ds in snap["data_structures"]:
                ds["highlights"] = {k: "success" for k in ds.get("highlights", {})}
        if kind == "error":
            snap["variables"]["error"] = error
        steps.append(
            {
                "line": s["line"],
                "description": text,
                "variables": snap["variables"],
                "data_structures": snap["data_structures"],
            }
        )
        prev_snap = snap
        prev_index = index_of[id(s)]

    if not steps:
        raise TraceError("The method returned before any line ran.")
    out = {
        "title": title or f"{name}({input_text})" if len(input_text) <= 80 else title or name,
        "code": code.rstrip("\n"),
        "language": "Python3",
        "steps": steps,
        "result": _result(result),
        "source": "run",
    }
    if recorder.truncated:
        out["truncated"] = True
    if stdout.getvalue():
        out["stdout"] = stdout.getvalue()[:4000]
    if error:
        out["error"] = error
    return out


if __name__ == "__main__":  # pragma: no cover - used by quick manual runs
    print(json.dumps(trace_solution(sys.stdin.read(), sys.argv[1]), indent=1))
