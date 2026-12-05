"""Example: 226. Invert Binary Tree, breadth first with a queue.

Usage:
    uv run python examples/invert_binary_tree.py
"""

from code_visualizer import visualize_trace_diagram

CODE = """class Solution:
    def invertTree(self, root: Optional[TreeNode]) -> Optional[TreeNode]:
        if not root:
            return None
        queue = deque([root])
        while queue:
            node = queue.popleft()
            node.left, node.right = node.right, node.left
            if node.left:
                queue.append(node.left)
            if node.right:
                queue.append(node.right)
        return root"""

# A complete tree in level order: the children of position i sit at 2i+1 and 2i+2.
tree = [4, 2, 7, 1, 3, 6, 9]


def subtree(pos):
    """Level-order positions of the subtree rooted at `pos`, level by level."""
    levels, level = [], [pos]
    while level and level[0] < len(tree):
        levels.append(level)
        level = [c for p in level for c in (2 * p + 1, 2 * p + 2)]
    return levels


def swap_children(pos):
    left, right = subtree(2 * pos + 1), subtree(2 * pos + 2)
    for a_level, b_level in zip(left, right, strict=True):
        for a, b in zip(a_level, b_level, strict=True):
            tree[a], tree[b] = tree[b], tree[a]


def snapshot(line, description, current, done, queued, node=None, final=False):
    highlights = {str(p): "visited" for p in done}
    highlights.update({str(p): "highlighted" for p in queued})
    if current is not None:
        highlights[str(current)] = "current"
    if final:
        highlights = {str(p): "success" for p in range(len(tree))}
    return {
        "line": line,
        "description": description,
        "variables": {"node": node, "queued": len(queued)},
        "data_structures": [
            {"type": "tree", "label": "root", "data": list(tree), "highlights": highlights},
            {"type": "queue", "label": "queue", "data": [tree[p] for p in queued]},
        ],
    }


queue, done = [0], []
steps = [snapshot(5, "Put the root 4 in the queue.", None, done, queue)]
while queue:
    pos = queue.pop(0)
    value = tree[pos]
    children = [c for c in (2 * pos + 1, 2 * pos + 2) if c < len(tree)]
    if children:
        swap_children(pos)
        a, b = tree[children[0]], tree[children[1]]
        text = f"Pop {value} and swap its children: left is now {a}, right is now {b}. Queue them."
    else:
        text = f"Pop {value}: a leaf, nothing to swap."
    queue.extend(children)
    steps.append(snapshot(8, text, pos, done, queue, node=value))
    done.append(pos)
steps.append(snapshot(12, "The queue is empty and every node is inverted. Return root.", None, done, [], final=True))

result = visualize_trace_diagram(title="226. Invert Binary Tree, root=[4,2,7,1,3,6,9]", steps=steps, code=CODE)
print(result["message"])
