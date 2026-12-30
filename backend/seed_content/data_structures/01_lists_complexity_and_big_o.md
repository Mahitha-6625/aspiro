# Lists, Complexity & Big-O

## What You Will Learn

By the end of this lesson, you will be able to:

- Explain what **Big-O notation** measures as input size `n` grows.
- Identify why Python list indexing `a[i]` and `.append()` are `O(1)` while `.insert(0, x)` and `x in a` are `O(n)`.
- Measure real execution time differences between constant, linear, and quadratic work.
- Choose list operations that keep programs responsive as data scales.

## Understanding the Concept

**Big-O notation** describes how quickly an algorithm's work grows as the input size `n` increases—ignoring constant factors so we can focus on the overall scaling curve:

- **`O(1)` (Constant time):** Work stays the same regardless of whether the list has 10 or 10 million items.
- **`O(log n)` (Logarithmic time):** Work grows by one step each time the problem doubles (such as binary search on a sorted list).
- **`O(n)` (Linear time):** Work scales directly with the number of items `n` (such as scanning every element once).
- **`O(n^2)` (Quadratic time):** Work grows with the square of `n`, commonly caused by nested loops or `O(n)` operations hidden inside an `O(n)` loop.

Under the hood, a Python `list` stores references in a contiguous dynamic array in memory. Because elements sit side by side at predictable memory offsets, jumping straight to `nums[i]` takes a single address calculation: **`O(1)`**. Adding or removing at the **end** (`append()`, `pop()`) also takes **`O(1)`** amortized time.

By contrast, inserting or removing at the **front or middle** (`insert(0, x)`, `pop(0)`, `remove(x)`) forces Python to shift every subsequent item in memory, costing **`O(n)`**. Checking `x in nums` also scans elements one by one in `O(n)`.

## Code Examples

### Example 1: Indexing vs Shifting Work in a List

```python
tasks = ["A", "B", "C", "D"]
print("O(1) read at index 2:", tasks[2])

tasks.append("E")       # O(1) amortized: adds at end
tasks.insert(0, "ZERO") # O(n): shifts all existing elements right
print("After edits:", tasks)
```

```output
O(1) read at index 2: C
After edits: ['ZERO', 'A', 'B', 'C', 'D', 'E']
```

### Example 2: Spotting Hidden O(n^2) Work vs Linear O(n)

```python
def slow_has_duplicate(nums):
    steps = 0
    for i in range(len(nums)):
        for j in range(i + 1, len(nums)):
            steps += 1
            if nums[i] == nums[j]:
                return True, steps
    return False, steps

def fast_count_steps(nums):
    seen = set()
    steps = 0
    for x in nums:
        steps += 1
        if x in seen:
            return True, steps
        seen.add(x)
    return False, steps

sample = list(range(100))
print("Nested loop:", slow_has_duplicate(sample))
print("Single pass:", fast_count_steps(sample))
```

```output
Nested loop: (False, 4950)
Single pass: (False, 100)
```

### Example 3: Pop From End vs Beginning

```python
items = [10, 20, 30, 40]
last_val = items.pop()     # O(1)
first_val = items.pop(0)   # O(n) - shifts remaining elements left
print("Popped:", last_val, first_val, "| Remaining:", items)
```

```output
Popped: 40 10 | Remaining: [20, 30]
```

## Common Mistakes and How to Fix Them

1. **Calling `.pop(0)` or `.insert(0, x)` inside a loop over large lists:** Doing an `O(n)` shift inside an `O(n)` loop turns code into `O(n^2)`.
   - **Fix:** Append to the end and reverse once (`O(n)` total), or use `collections.deque` for `O(1)` operations at both ends.
2. **Repeatedly concatenating strings or scanning a list for membership inside a loop:** `if item in huge_list:` runs a linear scan on every iteration.
   - **Fix:** Convert the lookup collection into a `set` beforehand so each membership check runs in `O(1)` average time.
3. **Confusing small input speed with Big-O scaling:** An `O(n^2)` loop can look instant on 20 items yet freeze on 50,000 items.
   - **Fix:** Count worst-case nested iterations as `n` scales up by 10x or 100x.

## Practice Questions

1. **If a Python list holds 1,000,000 numbers, roughly which is faster: `nums[999999]` or `999999 in nums`, and why?**

:::answer
`nums[999999]` is far faster because direct index lookup jumps straight to the memory slot in `O(1)` time, whereas `999999 in nums` scans from index `0` to the end in `O(n)` time.
:::

2. **What is the overall time complexity of looping `n` times and calling `items.insert(0, i)` in each iteration?**

:::answer
It is `O(n^2)`. Each of the `n` insertions shifts up to `n` existing elements to the right, performing roughly `n * (n - 1) / 2` shifts in total.
:::

3. **Order these complexities from fastest-growing to slowest-growing as `n` becomes huge: `O(n log n)`, `O(1)`, `O(n^2)`, `O(n)`.**

:::answer
Fastest runtime scaling (smallest work growth) to slowest: `O(1) < O(n) < O(n log n) < O(n^2)`.
:::

## Summary

Python lists behave like dynamic arrays: reading by index and appending at the end run in `O(1)`, whereas inserting or deleting near the front and scanning with `in` cost `O(n)`. Watching for `O(n)` calls hidden inside loops prevents accidental `O(n^2)` bottlenecks.
