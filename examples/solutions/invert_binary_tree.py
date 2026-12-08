# 226. Invert Binary Tree
# codeviz run examples/solutions/invert_binary_tree.py --input "root = [4,2,7,1,3,6,9]"
class Solution:
    def invertTree(self, root: Optional[TreeNode]) -> Optional[TreeNode]:
        if not root:
            return None
        root.left, root.right = root.right, root.left
        self.invertTree(root.left)
        self.invertTree(root.right)
        return root
