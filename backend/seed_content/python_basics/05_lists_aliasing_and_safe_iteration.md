# Lists, Aliasing & Safe Iteration

## What You Will Learn

By the end of this lesson, you will be able to:

- Mutate lists intentionally using `.append()`, `.extend()`, and slicing.
- Distinguish between creating a **reference alias** (`b = a`) and making an **independent shallow copy** (`b = a.copy()`).
- Explain why removing elements from a list during a forward `for` loop skips elements.
- Filter and transform lists safely using list comprehensions.

## Understanding the Concept

Unlike strings and integers, Python **lists are mutable**: you can add, remove, and replace elements inside an existing list object without building a new list from scratch. While mutability makes lists flexible and fast, it introduces two classic bugs: **accidental aliasing** and **loop skipping**.

When you write `b = a` on a list `a`, Python does **not** copy the elements into a second list. Instead, both `a` and `b` point to the exact same list object in memory—`b` is simply an alias for `a`. Mutating `b` via `b.append(99)` also changes `a`. To create a separate list whose top-level changes do not leak back to `a`, make a shallow copy using `a.copy()`, `list(a)`, or slice copying `a[:]`.

The second trap happens when modifying a list's length while iterating forward over it with `for x in items:`. Internally, Python tracks a hidden position index (`0, 1, 2, ...`). When you call `items.remove(x)` at index `1`, every later element shifts one spot to the left, so the element that used to be at index `2` slides into index `1`—and the loop advances straight to index `2`, skipping that shifted item completely!

## Code Examples

### Example 1: List Aliasing vs Shallow Copying

```python
original = [10, 20]
alias = original
clone = original.copy()

alias.append(30)
clone.append(99)

print("original:", original)
print("alias:   ", alias)
print("clone:   ", clone)
```

```output
original: [10, 20, 30]
alias:    [10, 20, 30]
clone:    [10, 20, 99]
```

### Example 2: Why Removing During Iteration Skips Items

```python
broken = [2, 4, 6, 7]
for n in broken:
    if n % 2 == 0:
        broken.remove(n)
print("Broken removal:", broken)

safe = [n for n in [2, 4, 6, 7] if n % 2 != 0]
print("Safe comprehension:", safe)
```

```output
Broken removal: [4, 7]
Safe comprehension: [7]
```

Notice how `broken` failed to remove `4`: removing `2` at index `0` shifted `4` into index `0`, so the loop moved directly to index `1` (`6`)!

### Example 3: append() vs extend()

```python
nums = [1, 2]
nums.append([3, 4])
print("After append:", nums)

nums2 = [1, 2]
nums2.extend([3, 4])
print("After extend:", nums2)
```

```output
After append: [1, 2, [3, 4]]
After extend: [1, 2, 3, 4]
```

## Common Mistakes and How to Fix Them

1. **Copying a list with `b = a`:** Later modifications to `b` unexpectedly corrupt `a`.
   - **Fix:** Use `b = a.copy()` (or `copy.deepcopy(a)` if the list contains nested mutable lists).
2. **Calling `list.remove()` inside a `for x in list` loop:** Adjacent matching elements get skipped as indices shift.
   - **Fix:** Build a fresh filtered list with a comprehension (`[x for x in items if keep(x)]`), or assign `items[:] = [x for x in items if keep(x)]` if callers still share a reference to `items`.
3. **Writing `nums = nums.append(5)`:** Methods like `.append()` and `.sort()` mutate the list in place and return `None`, wiping out your variable.
   - **Fix:** Call `nums.append(5)` as its own statement without reassigning.

## Practice Questions

1. **What does `a = [1, 2]; b = a[:]; b.append(3); print(a)` output?**

:::answer
It outputs `[1, 2]`. Slice notation `a[:]` creates an independent shallow copy, so appending `3` to `b` leaves `a` unchanged.
:::

2. **What happens if you run `x = [3, 1, 2]; x = x.sort(); print(x)`?**

:::answer
It prints `None`. `list.sort()` sorts `x` in place and returns `None`; use `sorted(x)` if you want a new sorted list returned, or call `x.sort()` on its own line.
:::

3. **Rewrite this buggy loop safely: `for s in scores: if s < 50: scores.remove(s)`**

:::answer
Replace it with a list comprehension: `scores = [s for s in scores if s >= 50]`.
:::

## Summary

Lists are mutable, which makes aliasing (`b = a`) and in-place mutation during iteration common sources of bugs. Copy lists explicitly with `.copy()` and filter lists cleanly using comprehensions instead of calling `.remove()` inside a `for` loop.
