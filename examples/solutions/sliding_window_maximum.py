# 239. Sliding Window Maximum
# codeviz run examples/solutions/sliding_window_maximum.py --input "nums = [1,3,-1,-3,5,3,6,7], k = 3"
class Solution:
    def maxSlidingWindow(self, nums: List[int], k: int) -> List[int]:
        dq = deque()
        res = []
        for r in range(len(nums)):
            while dq and nums[dq[-1]] < nums[r]:
                dq.pop()
            dq.append(r)
            if dq[0] <= r - k:
                dq.popleft()
            if r >= k - 1:
                res.append(nums[dq[0]])
        return res
