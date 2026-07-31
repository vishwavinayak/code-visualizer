"""Example: Sliding Window Maximum — single-file multi-step trace.

Generates ONE Excalidraw file with all 4 iterations visualized.

Usage:
    uv run python examples/sliding_window_maximum.py
"""

from code_visualizer.tools.visualize_trace import visualize_trace_diagram

nums = [8, 7, 6, 9]
k = 2

steps = [
    {
        "step_number": 1,
        "description": "r=0 (val=8): Append index 0 to deque. Window size (1) < k (2) → Building initial window.",
        "data_structures": [
            {"type": "array", "data": nums, "pointers": {"l": 0, "r": 0}, "highlights": {"0": "current"}, "label": "nums"},
            {"type": "queue", "data": ["idx:0 (val:8)"], "label": "Deque"},
            {"type": "array", "data": [], "label": "output"},
        ],
    },
    {
        "step_number": 2,
        "description": "r=1 (val=7): Append index 1 to deque. Window [8,7] full → Max=8. output=[8], l=1.",
        "data_structures": [
            {"type": "array", "data": nums, "pointers": {"l": 1, "r": 1}, "highlights": {"0": "highlighted", "1": "current"}, "label": "nums"},
            {"type": "queue", "data": ["idx:0 (val:8)", "idx:1 (val:7)"], "label": "Deque"},
            {"type": "array", "data": [8], "highlights": {"0": "found"}, "label": "output"},
        ],
    },
    {
        "step_number": 3,
        "description": "r=2 (val=6): Index 0 expired → popleft(). Max=7. output=[8,7], l=2.",
        "data_structures": [
            {"type": "array", "data": nums, "pointers": {"l": 2, "r": 2}, "highlights": {"1": "highlighted", "2": "current"}, "label": "nums"},
            {"type": "queue", "data": ["idx:1 (val:7)", "idx:2 (val:6)"], "label": "Deque"},
            {"type": "array", "data": [8, 7], "highlights": {"0": "found", "1": "found"}, "label": "output"},
        ],
    },
    {
        "step_number": 4,
        "description": "r=3 (val=9): 9 > 6 and 7 → Pop all smaller! Deque=[idx:3]. Max=9. output=[8,7,9].",
        "data_structures": [
            {"type": "array", "data": nums, "pointers": {"l": 3, "r": 3}, "highlights": {"2": "visited", "3": "found"}, "label": "nums"},
            {"type": "queue", "data": ["idx:3 (val:9)"], "label": "Deque"},
            {"type": "array", "data": [8, 7, 9], "highlights": {"0": "found", "1": "found", "2": "found"}, "label": "output"},
        ],
    },
]

res = visualize_trace_diagram(
    title="LeetCode 239: Sliding Window Maximum — nums=[8, 7, 6, 9], k=2",
    steps=steps,
    layout_direction="vertical",
)

print(f"\n{'=' * 56}")
print(f"🎉 SINGLE FILE GENERATED SUCCESSFULLY!")
print(f"📁 Output: {res['filepath']}")
print(f"📊 Elements: {res['element_count']} | Steps: {res['step_count']}")
print(f"{'=' * 56}\n")
