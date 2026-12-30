# Control Flow & range() Loops

## What You Will Learn

By the end of this lesson, you will be able to:

- Branch program execution cleanly using `if`, `elif`, and `else`.
- Write accurate boolean conditions without operator precedence traps.
- Generate integer sequences with `range(start, stop, step)` without off-by-one bugs.
- Choose cleanly between `for` loops and `while` loops.

## Understanding the Concept

Without control flow, a program simply executes every line once from top to bottom. **Conditionals** (`if`, `elif`, `else`) let your code choose one path based on truth values, while **loops** (`for`, `while`) repeat a block of work across many items or until a condition changes.

Python relies strictly on indentation (conventionally four spaces) to group statements inside conditionals and loops. Only the first matching `if` or `elif` branch runs; `else` acts as a fallback when every preceding condition is `False`.

When looping over counting numbers, Python programmers use `range()`. Calling `range(stop)` begins at `0` and ends at `stop - 1`—the upper bound is always **excluded**. Calling `range(start, stop)` starts at `start` and stops right before `stop`, while an optional third argument sets the `step` (which can be negative to count backward).

Be careful with compound boolean checks using `and` and `or`. Every side of `or` and `and` must be a full boolean comparison. Writing `if choice == "y" or "Y":` does not ask Python whether `choice` equals either letter; Python parses it as `(choice == "y") or ("Y")`, and any non-empty string evaluates as truthy!

## Code Examples

### Example 1: Grading Thresholds with if / elif / else

```python
score = 78
if score >= 90:
    grade = "A"
elif score >= 75:
    grade = "B"
elif score >= 60:
    grade = "C"
else:
    grade = "Needs Review"
print("Grade:", grade)
```

```output
Grade: B
```

### Example 2: Half-Open Bounds in range()

```python
print(list(range(5)))
print(list(range(1, 6)))
print(list(range(10, 0, -3)))
```

```output
[0, 1, 2, 3, 4]
[1, 2, 3, 4, 5]
[10, 7, 4, 1]
```

### Example 3: Combining Loops and Guard Conditions

```python
total_even = 0
for n in range(1, 7):
    if n % 2 == 0:
        total_even += n
print("Even sum from 1 to 6:", total_even)

count = 3
while count > 0:
    print(count, end=" ")
    count -= 1
print("Go!")
```

```output
Even sum from 1 to 6: 12
3 2 1 Go!
```

## Common Mistakes and How to Fix Them

1. **Off-by-one stop value in `range()`:** Writing `range(1, n)` to sum `1` through `n` stops at `n - 1` and silently misses `n`.
   - **Fix:** Use `range(1, n + 1)` whenever the upper endpoint should be inclusive.
2. **Incomplete comparison after `or`:** Writing `if status == 1 or 2:` always passes because `2` by itself is truthy, even when `status == 5`.
   - **Fix:** Repeat the comparison or check membership with `in`: `if status == 1 or status == 2:` or `if status in (1, 2):`.
3. **Forgetting to update the `while` loop variable:** Omitting `count -= 1` inside a `while count > 0:` loop causes an infinite loop.
   - **Fix:** Ensure every path through a `while` loop modifies state toward the exit condition, or prefer `for` when iterating a known sequence.

## Practice Questions

1. **How many times does `for k in range(2, 8, 2):` run, and what values does `k` take?**

:::answer
It runs `3` times, taking the values `2`, `4`, and `6`. Because `8` is the excluded upper bound, the loop stops before reaching `8`.
:::

2. **Why does `x = 10; print(x == 1 or 2)` print `2` instead of `False`?**

:::answer
Equality (`==`) has higher precedence than `or`, so Python evaluates `(10 == 1) or 2`, which simplifies to `False or 2`. The `or` operator returns the first truthy operand, which is `2`. Write `x == 1 or x == 2` instead.
:::

3. **Write a single `range(...)` call that produces `[5, 4, 3, 2, 1]`.**

:::answer
`range(5, 0, -1)` starts at `5`, decrements by `1`, and stops before reaching `0`.
:::

## Summary

Use `if`/`elif`/`else` with complete boolean comparisons to branch cleanly, and remember that `range(start, stop)` always includes `start` and excludes `stop`. Writing `range(1, n + 1)` avoids most off-by-one counting mistakes.
