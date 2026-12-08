# 206. Reverse Linked List
# codeviz run examples/solutions/reverse_linked_list.py --input "head = [1,2,3,4,5]"
class Solution:
    def reverseList(self, head: Optional[ListNode]) -> Optional[ListNode]:
        prev, curr = None, head
        while curr:
            nxt = curr.next
            curr.next = prev
            prev = curr
            curr = nxt
        return prev
