# 1. Two Sum
# codeviz run examples/solutions/two_sum.py --input "nums = [2,7,11,15], target = 9"
class Solution:
    def twoSum(self, nums: List[int], target: int) -> List[int]:
        seen = {}
        for i, x in enumerate(nums):
            if target - x in seen:
                return [seen[target - x], i]
            seen[x] = i
