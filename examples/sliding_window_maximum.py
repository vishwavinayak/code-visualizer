"""Example: Sliding Window Maximum — single-file multi-step trace.

Generates ONE interactive HTML player with every iteration, the source code
(with the executing line highlighted) and the scalar variables per step.

Usage:
    uv run python examples/sliding_window_maximum.py
"""

from code_visualizer import visualize_trace_diagram

CODE = """class Solution:
    def maxSlidingWindow(self, nums: List[int], k: int) -> List[int]:
        dq = deque()  # indices; their values are decreasing
        output = []
        for r in range(len(nums)):
            while dq and nums[dq[-1]] < nums[r]:
                dq.pop()
            dq.append(r)
            if dq[0] <= r - k:
                dq.popleft()
            if r >= k - 1:
                output.append(nums[dq[0]])
        return output"""

nums = [8, 7, 6, 9]
k = 2


def step(line, description, variables, pointers, highlights, dq, output, output_hl=None):
    return {
        "line": line,
        "description": description,
        "variables": variables,
        "data_structures": [
            {"type": "array", "label": "nums", "data": nums, "pointers": pointers, "highlights": highlights},
            {"type": "queue", "label": "dq", "data": dq},
            {"type": "array", "label": "output", "data": output, "highlights": output_hl or {}},
        ],
    }


steps = [
    step(
        4,
        "Initialise an empty deque of indices (values kept decreasing) and an empty output list.",
        {"k": k},
        {},
        {},
        [],
        [],
    ),
    step(
        8,
        "r=0 (8): deque is empty, so append index 0. The window [-1..0] is not full yet (l=-1 is off the array).",
        {"k": k, "r": 0, "nums[r]": 8},
        {"l": -1, "r": 0},
        {"0": "current"},
        ["0 (8)"],
        [],
    ),
    step(
        12,
        "r=1 (7): 8 ≥ 7 so nothing is popped; append index 1. Window [0..1] is full → max is nums[dq[0]] = 8.",
        {"k": k, "r": 1, "nums[r]": 7},
        {"l": 0, "r": 1},
        {"0": "found", "1": "current"},
        ["0 (8)", "1 (7)"],
        [8],
    ),
    step(
        10,
        "r=2 (6): append index 2. dq[0]=0 ≤ r-k=0, so index 0 has left the window → popleft().",
        {"k": k, "r": 2, "nums[r]": 6},
        {"l": 1, "r": 2},
        {"0": "visited", "1": "highlighted", "2": "current"},
        ["1 (7)", "2 (6)"],
        [8],
    ),
    step(
        12,
        "r=2: the front of the deque is the window max → append nums[1] = 7.",
        {"k": k, "r": 2, "nums[r]": 6},
        {"l": 1, "r": 2},
        {"0": "visited", "1": "found", "2": "current"},
        ["1 (7)", "2 (6)"],
        [8, 7],
    ),
    step(
        7,
        "r=3 (9): 6 < 9 and 7 < 9, so both can never be a max again → pop them from the back.",
        {"k": k, "r": 3, "nums[r]": 9},
        {"l": 2, "r": 3},
        {"0": "visited", "1": "visited", "2": "comparing", "3": "current"},
        [],
        [8, 7],
    ),
    step(
        12,
        "r=3: append index 3; it is the only candidate → window [2..3] max is 9.",
        {"k": k, "r": 3, "nums[r]": 9},
        {"l": 2, "r": 3},
        {"0": "visited", "1": "visited", "2": "visited", "3": "found"},
        ["3 (9)"],
        [8, 7, 9],
    ),
    step(
        13,
        "Loop finished. Return [8, 7, 9]. Each index is pushed and popped at most once → O(n).",
        {"k": k},
        {},
        {str(i): "visited" for i in range(4)},
        ["3 (9)"],
        [8, 7, 9],
        {"0": "success", "1": "success", "2": "success"},
    ),
]

result = visualize_trace_diagram(
    title="239. Sliding Window Maximum, nums=[8,7,6,9], k=2",
    steps=steps,
    code=CODE,
)
print(result["message"])
