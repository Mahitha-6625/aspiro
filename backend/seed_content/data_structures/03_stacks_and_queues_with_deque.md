# Stacks & Queues with deque

## What You Will Learn

By the end of this lesson, you will be able to:

- Contrast **LIFO (Last-In, First-Out)** stack behavior with **FIFO (First-In, First-Out)** queue behavior.
- Implement both stacks and queues cleanly using `collections.deque` in `O(1)` time.
- Explain why `deque.popleft()` outperforms `list.pop(0)` for queues.
- Solve classic stack and queue problems such as bracket validation and breadth-first simulation.

## Understanding the Concept

Both stacks and queues restrict where you add and remove items so your program maintains strict processing order:

- A **Stack** works like a stack of dinner plates—**LIFO (Last-In, First-Out)**. You push a new item onto the top and pop the most recently added item off the top. Stacks power function call frames, undo/redo history, and syntax bracket matching.
- A **Queue** works like a checkout line—**FIFO (First-In, First-Out)**. New items join at the back (enqueue) and leave from the front (dequeue) in exact arrival order. Queues power task schedulers, print spools, and Breadth-First Search (BFS).

While a Python `list` makes a fine stack (`append()` + `pop()` are both `O(1)`), a `list` is a **poor queue** because removing from index `0` (`pop(0)`) shifts every remaining element left in `O(n)` time. Python's **`collections.deque`** (double-ended queue) solves this with a linked block structure that guarantees **`O(1)`** `append()`, `pop()`, `appendleft()`, and `popleft()` at both ends.

## Code Examples

### Example 1: Balanced Brackets Using a Stack

```python
def is_balanced(expr):
    pairs = {")": "(", "]": "[", "}": "{"}
    stack = []
    for ch in expr:
        if ch in "([{":
            stack.append(ch)
        elif ch in pairs:
            if not stack or stack.pop() != pairs[ch]:
                return False
    return len(stack) == 0

print("([{}]):", is_balanced("([{}])"))
print("([)]:  ", is_balanced("([)]"))
print("((:    ", is_balanced("(("))
```

```output
([{}]): True
([)]:   False
((:     False
```

### Example 2: FIFO Task Queue Using collections.deque

```python
from collections import deque

queue = deque(["job-1", "job-2"])
queue.append("job-3")       # Enqueue at right in O(1)
first = queue.popleft()     # Dequeue from left in O(1)
second = queue.popleft()

print("Processed:", first, "then", second)
print("Remaining queue:", list(queue))
```

```output
Processed: job-1 then job-2
Remaining queue: ['job-3']
```

### Example 3: Level-Order Traversal Pattern with a Queue

```python
from collections import deque

graph = {"Start": ["A", "B"], "A": ["C"], "B": ["D"], "C": [], "D": []}
visited = []
q = deque(["Start"])

while q:
    node = q.popleft()
    visited.append(node)
    for nxt in graph[node]:
        q.append(nxt)

print("BFS order:", " -> ".join(visited))
```

```output
BFS order: Start -> A -> B -> C -> D
```

## Common Mistakes and How to Fix Them

1. **Popping from an empty stack or queue:** Calling `stack.pop()` or `q.popleft()` when empty raises `IndexError`.
   - **Fix:** Always check `if stack:` or `while q:` before popping.
2. **Using `list.pop(0)` to implement a FIFO queue:** Looks identical on 10 items, but scales to `O(n^2)` on 100,000 items.
   - **Fix:** Import `from collections import deque` and call `.popleft()`.
3. **Forgetting to check `len(stack) == 0` at the end of bracket validation:** Inputs like `"((()"` never hit a mismatching closing bracket, yet leave unclosed openers on the stack.
   - **Fix:** Return `len(stack) == 0` rather than blindly returning `True` after the loop.

## Practice Questions

1. **If you push `"X"`, push `"Y"`, pop once, and push `"Z"` onto a Stack, what is the next item popped?**

:::answer
`"Z"`. After `"X"` and `"Y"` are pushed, the pop removes `"Y"`, leaving `"X"`. Pushing `"Z"` places `"Z"` on top, so the next pop returns `"Z"`.
:::

2. **Why is `collections.deque` preferred over Python's `list` when building a FIFO queue?**

:::answer
`deque.popleft()` removes the front element in `O(1)` time without shifting memory, whereas `list.pop(0)` takes `O(n)` time per dequeue because every remaining item shifts one slot left.
:::

3. **What happens if you enqueue `1, 2, 3` into an empty `deque` with `.append()` and dequeue twice with `.popleft()`?**

:::answer
`1` is returned first and `2` second, leaving `deque([3])` because a queue operates in FIFO order.
:::

## Summary

Use a Stack (LIFO) for nested matching, backtracking, and reversing order; use a Queue (FIFO) for arrival-order processing and breadth-first traversal. With `collections.deque`, operations on both ends run in `O(1)` time.
