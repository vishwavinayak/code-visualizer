"""Example: 141. Linked List Cycle, Floyd's slow and fast pointers.

Usage:
    uv run python examples/linked_list_cycle.py
"""

from code_visualizer import visualize_trace_diagram

CODE = """class Solution:
    def hasCycle(self, head: Optional[ListNode]) -> bool:
        slow = fast = head
        while fast and fast.next:
            slow = slow.next
            fast = fast.next.next
            if slow is fast:
                return True
        return False"""

values = [3, 2, 0, -4]
POS = 1  # the tail links back to index 1


def nxt(i):
    return i + 1 if i < len(values) - 1 else POS


def snapshot(line, description, slow, fast, seen, met=False):
    highlights = {str(i): "visited" for i in seen}
    if met:
        highlights[str(slow)] = "found"
    else:
        highlights[str(fast)] = "comparing"
        highlights[str(slow)] = "current"
    return {
        "line": line,
        "description": description,
        "variables": {"slow": values[slow], "fast": values[fast], "cycle": True if met else None},
        "data_structures": [
            {
                "type": "linkedlist",
                "label": "head",
                "data": values,
                "pointers": {"slow": slow, "fast": fast},
                "highlights": highlights,
                "connections": [[len(values) - 1, POS]],
            }
        ],
    }


slow = fast = 0
seen = set()
steps = [snapshot(3, "slow and fast both start at the head, 3. The tail -4 links back to node 2.", slow, fast, seen)]
while True:
    seen.add(slow)
    slow, fast = nxt(slow), nxt(nxt(fast))
    if slow == fast:
        text = f"slow and fast meet at {values[slow]}: the list has a cycle."
        steps.append(snapshot(7, text, slow, fast, seen, met=True))
        break
    text = f"slow moves one node to {values[slow]}, fast moves two to {values[fast]}."
    steps.append(snapshot(6, text, slow, fast, seen))
steps.append(snapshot(8, "Return True.", slow, fast, seen, met=True))

result = visualize_trace_diagram(title="141. Linked List Cycle, head=[3,2,0,-4], pos=1", steps=steps, code=CODE)
print(result["message"])
