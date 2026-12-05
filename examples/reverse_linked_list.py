"""Example: 206. Reverse Linked List, iterative, with prev / curr / nxt pointers.

Usage:
    uv run python examples/reverse_linked_list.py
"""

from code_visualizer import visualize_trace_diagram

CODE = """class Solution:
    def reverseList(self, head: Optional[ListNode]) -> Optional[ListNode]:
        prev, curr = None, head
        while curr:
            nxt = curr.next
            curr.next = prev
            prev = curr
            curr = nxt
        return prev"""

values = [1, 2, 3, 4, 5]


def snapshot(line, description, reversed_part, remaining, *, nxt=None, done=False):
    """`reversed_part` starts at prev; `remaining` starts at curr."""
    rest = {"type": "linkedlist", "label": "curr", "data": remaining, "pointers": {}, "highlights": {}}
    if remaining:
        rest["pointers"]["curr"] = 0
        rest["highlights"]["0"] = "current"
        if nxt is not None and len(remaining) > 1:
            rest["pointers"]["nxt"] = 1
            rest["highlights"]["1"] = "highlighted"
    rev = {"type": "linkedlist", "label": "prev", "data": reversed_part, "pointers": {}, "highlights": {}}
    if reversed_part:
        rev["pointers"]["prev"] = 0
        rev["highlights"] = {str(i): "success" if done else "visited" for i in range(len(reversed_part))}
    return {
        "line": line,
        "description": description,
        "variables": {
            "prev": reversed_part[0] if reversed_part else None,
            "curr": remaining[0] if remaining else None,
            "nxt": nxt,
        },
        "data_structures": [rest, rev],
    }


steps = [snapshot(3, "Start: prev is null and curr is the head, 1.", [], values)]
reversed_part, remaining = [], list(values)
while remaining:
    node = remaining[0]
    nxt = remaining[1] if len(remaining) > 1 else None
    shown = nxt if nxt is not None else "null"
    steps.append(snapshot(5, f"Save nxt = {shown} before cutting the link.", reversed_part, remaining, nxt=nxt))
    reversed_part = [node, *reversed_part]
    remaining = remaining[1:]
    target = reversed_part[1] if len(reversed_part) > 1 else "null"
    text = f"Point {node}.next at {target}, then move prev to {node} and curr to {shown}."
    steps.append(snapshot(8, text, reversed_part, remaining))
steps.append(snapshot(9, "curr is null: return prev, the new head 5.", reversed_part, [], done=True))

result = visualize_trace_diagram(title="206. Reverse Linked List, head=[1,2,3,4,5]", steps=steps, code=CODE)
print(result["message"])
