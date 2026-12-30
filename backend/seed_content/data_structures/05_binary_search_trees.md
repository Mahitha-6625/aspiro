# Binary Search Trees

## What You Will Learn

By the end of this lesson, you will be able to:

- State the **Binary Search Tree (BST)** ordering invariant at every node.
- Search and insert keys in a BST and trace recursive traversals (**in-order**, **pre-order**, **post-order**).
- Explain why **in-order traversal** of a valid BST always produces sorted ascending output.
- Contrast search efficiency on balanced (`O(log n)`) vs skewed (`O(n)`) trees.

## Understanding the Concept

A **Binary Tree** is a hierarchical structure made of nodes where each node holds a value and up to two children: `left` and `right`. A **Binary Search Tree (BST)** adds one strict ordering rule—called the **BST invariant**:

> For **every** node `N`: every key in `N.left` is strictly smaller than `N.value`, and every key in `N.right` is strictly larger than `N.value` (assuming distinct keys).

Because this property holds at every level, searching a BST feels like binary search: compare your target with the current node; if smaller go left, if larger go right, discarding half the remaining tree at each step—provided the tree stays roughly **balanced** (`O(log n)` height). However, inserting already-sorted numbers (`1, 2, 3, 4, 5`) into a naive BST creates a one-sided chain (a **skewed tree**), degrading height and search complexity to **`O(n)`**.

Three classic Depth-First Search (DFS) traversals visit nodes in different orders:

- **In-order (`Left -> Node -> Right`):** Produces all BST values in **sorted ascending order**.
- **Pre-order (`Node -> Left -> Right`):** Useful for copying or serializing tree structure.
- **Post-order (`Left -> Right -> Node`):** Visits children before the parent, useful for deleting nodes or evaluating bottom-up properties like height.

## Code Examples

### Example 1: Defining, Inserting, and Searching a BST

```python
class Node:
    def __init__(self, val):
        self.val = val
        self.left = None
        self.right = None

def insert(root, val):
    if root is None:
        return Node(val)
    if val < root.val:
        root.left = insert(root.left, val)
    elif val > root.val:
        root.right = insert(root.right, val)
    return root

def contains(root, target):
    cur = root
    while cur is not None:
        if target == cur.val:
            return True
        cur = cur.left if target < cur.val else cur.right
    return False

root = None
for v in [8, 3, 10, 1, 6, 14]:
    root = insert(root, v)

print("Contains 6:", contains(root, 6))
print("Contains 7:", contains(root, 7))
```

```output
Contains 6: True
Contains 7: False
```

### Example 2: In-Order, Pre-Order, and Post-Order Traversals

```python
class Node:
    def __init__(self, val, left=None, right=None):
        self.val, self.left, self.right = val, left, right

tree = Node(8, Node(3, Node(1), Node(6)), Node(10, None, Node(14)))

def inorder(n, out):
    if n:
        inorder(n.left, out)
        out.append(n.val)
        inorder(n.right, out)

def preorder(n, out):
    if n:
        out.append(n.val)
        preorder(n.left, out)
        preorder(n.right, out)

def postorder(n, out):
    if n:
        postorder(n.left, out)
        postorder(n.right, out)
        out.append(n.val)

a, b, c = [], [], []
inorder(tree, a)
preorder(tree, b)
postorder(tree, c)
print("In-order:  ", a)
print("Pre-order: ", b)
print("Post-order:", c)
```

```output
In-order:   [1, 3, 6, 8, 10, 14]
Pre-order:  [8, 3, 1, 6, 10, 14]
Post-order: [1, 6, 3, 14, 10, 8]
```

## Common Mistakes and How to Fix Them

1. **Validating a BST by checking only immediate children (`left.val < node.val < right.val`):** A node inside the left subtree could still violate the root's upper bound (for example, `9` tucked under `3`'s right child when the root is `8`).
   - **Fix:** Validate recursively by passing allowed `(min_bound, max_bound)` ranges down to every subtree.
2. **Forgetting to assign `root = insert(root, val)` or `root.left = insert(...)`:** Creating a `Node` inside `insert` without reconnecting it loses new leaves.
   - **Fix:** Always return the subtree root from `insert` and store it in the parent's `.left` or `.right` reference.
3. **Assuming every BST automatically gives `O(log n)` search:** Inserting ascending data builds a linked-list chain with `O(n)` lookup.
   - **Fix:** Self-balancing trees (AVL, Red-Black, or database B-Trees) rebalance after updates to keep height `O(log n)`.

## Practice Questions

1. **What order are values printed by an in-order traversal of a valid Binary Search Tree?**

:::answer
Sorted ascending order (from smallest to largest), because every value in the left subtree precedes the root, which precedes every value in the right subtree.
:::

2. **What is the search time complexity of a BST containing 1,000 numbers inserted strictly in ascending order `1, 2, ..., 1000`?**

:::answer
`O(n)` worst-case time, because inserting sorted keys attaches every node as a right child, forming a completely skewed chain of height `1000`.
:::

3. **Which DFS traversal visits the root node LAST?**

:::answer
Post-order traversal (`Left -> Right -> Node`) visits both child subtrees completely before visiting the root node.
:::

## Summary

A Binary Search Tree organizes keys so smaller values branch left and larger values branch right, making in-order traversal emit sorted data. Balanced BSTs search in `O(log n)`, while skewed trees degrade to `O(n)`.
