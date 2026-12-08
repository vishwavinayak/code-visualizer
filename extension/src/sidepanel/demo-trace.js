// Built-in trace for "239. Sliding Window Maximum", shown by the Demo button so the
// visualizer can be explored without a LeetCode tab.

const DEMO_CODE = `class Solution:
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
        return output`;

const NUMS = [8, 7, 6, 9];

export const DEMO_TRACE = {
  title: "239. Sliding Window Maximum, nums=[8,7,6,9], k=2",
  code: DEMO_CODE,
  language: "Python3",
  steps: [
    {
      line: 4,
      description: "Initialise an empty deque of indices (values kept decreasing) and an empty output list.",
      variables: { k: 2 },
      data_structures: [
        { type: "array", label: "nums", data: NUMS },
        { type: "queue", label: "dq", data: [] },
        { type: "array", label: "output", data: [] },
      ],
    },
    {
      line: 8,
      description: "r=0 (8): deque is empty, so append index 0. The window [-1..0] is not full yet (l=-1 is off the array).",
      variables: { k: 2, r: 0, "nums[r]": 8 },
      data_structures: [
        { type: "array", label: "nums", data: NUMS, pointers: { l: -1, r: 0 }, highlights: { 0: "current" } },
        { type: "queue", label: "dq", data: ["0 (8)"] },
        { type: "array", label: "output", data: [] },
      ],
    },
    {
      line: 12,
      description: "r=1 (7): 8 ≥ 7 so nothing is popped; append index 1. The window [0..1] is full → its max is nums[dq[0]] = 8.",
      variables: { k: 2, r: 1, "nums[r]": 7 },
      data_structures: [
        { type: "array", label: "nums", data: NUMS, pointers: { l: 0, r: 1 }, highlights: { 0: "found", 1: "current" } },
        { type: "queue", label: "dq", data: ["0 (8)", "1 (7)"] },
        { type: "array", label: "output", data: [8] },
      ],
    },
    {
      line: 10,
      description: "r=2 (6): append index 2. dq[0]=0 ≤ r-k=0, so index 0 has left the window → popleft().",
      variables: { k: 2, r: 2, "nums[r]": 6 },
      data_structures: [
        { type: "array", label: "nums", data: NUMS, pointers: { l: 1, r: 2 }, highlights: { 0: "visited", 1: "highlighted", 2: "current" } },
        { type: "queue", label: "dq", data: ["1 (7)", "2 (6)"] },
        { type: "array", label: "output", data: [8] },
      ],
    },
    {
      line: 12,
      description: "r=2: the front of the deque is the window max → append nums[1] = 7.",
      variables: { k: 2, r: 2, "nums[r]": 6 },
      data_structures: [
        { type: "array", label: "nums", data: NUMS, pointers: { l: 1, r: 2 }, highlights: { 0: "visited", 1: "found", 2: "current" } },
        { type: "queue", label: "dq", data: ["1 (7)", "2 (6)"] },
        { type: "array", label: "output", data: [8, 7] },
      ],
    },
    {
      line: 7,
      description: "r=3 (9): 6 < 9 and 7 < 9, so both indices can never be a max again → pop them from the back.",
      variables: { k: 2, r: 3, "nums[r]": 9 },
      data_structures: [
        { type: "array", label: "nums", data: NUMS, pointers: { l: 2, r: 3 }, highlights: { 0: "visited", 1: "visited", 2: "comparing", 3: "current" } },
        { type: "queue", label: "dq", data: [] },
        { type: "array", label: "output", data: [8, 7] },
      ],
    },
    {
      line: 12,
      description: "r=3: append index 3; it is the only candidate → window [2..3] max is 9.",
      variables: { k: 2, r: 3, "nums[r]": 9 },
      data_structures: [
        { type: "array", label: "nums", data: NUMS, pointers: { l: 2, r: 3 }, highlights: { 0: "visited", 1: "visited", 2: "visited", 3: "found" } },
        { type: "queue", label: "dq", data: ["3 (9)"] },
        { type: "array", label: "output", data: [8, 7, 9] },
      ],
    },
    {
      line: 13,
      description: "Loop finished. Return [8, 7, 9]. Each index is pushed and popped at most once → O(n).",
      variables: { k: 2 },
      data_structures: [
        { type: "array", label: "nums", data: NUMS, highlights: { 0: "visited", 1: "visited", 2: "visited", 3: "visited" } },
        { type: "queue", label: "dq", data: ["3 (9)"] },
        { type: "array", label: "output", data: [8, 7, 9], highlights: { 0: "success", 1: "success", 2: "success" } },
      ],
    },
  ],
};
