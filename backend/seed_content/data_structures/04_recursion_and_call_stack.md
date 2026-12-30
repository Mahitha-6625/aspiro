# Recursion & Call Stack

## What You Will Learn

By the end of this lesson, you will be able to:

- Identify the two essential pieces of every recursive function: the **base case** and the **recursive step**.
- Trace how recursive calls push and pop **stack frames** on Python's call stack.
- Distinguish between naive recursion (`O(2^n)`) and memoized/iterative solutions.
- Prevent `RecursionError` caused by missing base cases or excessive depth.

## Understanding the Concept

**Recursion** occurs when a function solves a problem by breaking it into a smaller version of the same problem and calling itself. Rather than looping manually, each call handles one step and delegates the rest.

Every valid recursive function requires two rules:

1. **Base case:** A stopping condition with an immediate answer that does not call the function again (for example, `if n <= 1: return 1`).
2. **Recursive step:** A call on a **strictly smaller** input moving closer to the base case (`return n * fact(n - 1)`).

Behind the scenes, Python manages function calls using a **call stack** (a LIFO stack of execution frames). Each recursive call pushes a brand-new frame storing its own local variables onto the stack, pauses the caller, and waits until the inner call executes `return`. Once a base case returns, frames unwind one by one back up to the top caller.

Because each active frame occupies memory, Python caps recursion depth (around 1,000 frames by default) and raises `RecursionError` if a base case is unreachable or the chain is too deep. Also watch out for overlapping subproblems—computing Fibonacci numbers naively recalculates the same values exponentially unless you cache results (memoization) or convert to an iterative loop.

## Code Examples

### Example 1: Tracing Factorial and Return Unwinding

```python
def factorial(n):
    if n <= 1:
        return 1
    result = n * factorial(n - 1)
    return result

print("0! =", factorial(0))
print("5! =", factorial(5))
```

```output
0! = 1
5! = 120
```

### Example 2: Visualizing Call Stack Depth

```python
def countdown(n, depth=0):
    indent = "  " * depth
    if n == 0:
        print(f"{indent}Base case reached (n=0)")
        return
    print(f"{indent}Enter n={n}")
    countdown(n - 1, depth + 1)
    print(f"{indent}Exit n={n}")

countdown(2)
```

```output
Enter n=2
  Enter n=1
    Base case reached (n=0)
  Exit n=1
Exit n=2
```

### Example 3: Recursive Sum vs Memoized Fibonacci

```python
from functools import lru_cache

@lru_cache(maxsize=None)
def fib(n):
    if n <= 1:
        return n
    return fib(n - 1) + fib(n - 2)

print([fib(i) for i in range(8)])
```

```output
[0, 1, 1, 2, 3, 5, 8, 13]
```

Without `@lru_cache`, calling `fib(35)` makes millions of repeated calls; with memoization, each value `0..n` is computed only once in `O(n)` time.

## Common Mistakes and How to Fix Them

1. **Missing or unreachable base case:** Calling `countdown(n - 1)` when `n = -1` and checking `if n == 0:` runs forever until `RecursionError: maximum recursion depth exceeded`.
   - **Fix:** Guard with inequality bounds such as `if n <= 0:` so negative or boundary inputs always terminate.
2. **Printing instead of returning inside the recursive step:** Writing `factorial(n - 1)` without `return` passes `None` up the stack, triggering a `TypeError` when multiplied by `n`.
   - **Fix:** Ensure both the base case and recursive branch execute explicit `return` statements.
3. **Using deep recursion on linear sequences of 10,000+ elements:** Exceeds Python's stack limit.
   - **Fix:** Rewrite linear chains as a simple `for` or `while` loop (`O(1)` stack space), reserving recursion for trees, divide-and-conquer, or bounded depths.

## Practice Questions

1. **What happens if you call `def f(n): return n + f(n - 1)` without an `if` statement?**

:::answer
Without a base case, `f` keeps pushing stack frames endlessly until Python stops it with a `RecursionError`.
:::

2. **For `factorial(4)`, how many stack frames exist at the deepest point (including `factorial(4)` down to `factorial(1)`)?**

:::answer
`4` frames (`factorial(4)` -> `factorial(3)` -> `factorial(2)` -> `factorial(1)`).
:::

3. **Why does `@lru_cache` speed up recursive `fib(n)` from exponential `O(2^n)` to linear `O(n)`?**

:::answer
It stores the return value for each argument `k` the first time `fib(k)` runs and reuses the cached result in `O(1)` on all repeated subcalls instead of recomputing the subtree.
:::

## Summary

Recursion solves self-similar problems using a base case to stop and a smaller subproblem step to progress. Remember that every active call stays on the call stack until it returns, so always write explicit `return` statements and memoize overlapping subproblems.
