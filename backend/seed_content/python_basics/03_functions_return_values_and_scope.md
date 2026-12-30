# Functions, Return Values & Scope

## What You Will Learn

By the end of this lesson, you will be able to:

- Define reusable functions with parameters and explicit `return` statements.
- Explain why `print()` displays output on screen while `return` passes a value back to the caller.
- Predict local versus global variable scope inside Python functions.
- Avoid the mutable default argument trap when writing default parameters.

## Understanding the Concept

A function packages a named task so you can reuse logic without copying and pasting code. Every function takes zero or more inputs (parameters), runs an indented body, and sends a result back to the caller with `return`.

One of the biggest beginner hurdles is confusing **`print()`** with **`return`**:

- `print(x)` sends text to the console so a human can read it, and `print()` itself returns `None`.
- `return x` hands the actual object `x` back to the expression that called the function so you can store it, compare it, or pass it to another function. If a function finishes without executing a `return` statement, Python automatically returns `None`.

Variables assigned inside a function live in **local scope**. They exist only while that function call is running and cannot leak out to overwrite variables of the same name outside the function. Functions follow the **LEGB** lookup order: Local, Enclosing, Global, Built-in. Reading a global variable inside a function works automatically, but assigning to that name creates a brand-new local variable unless you explicitly pass values in and `return` updated values out (which is much cleaner and safer than using `global`).

Finally, default parameter values are evaluated **once** when Python defines the function—not on every call. Using a mutable list `items=[]` as a default shares one list across all future calls.

## Code Examples

### Example 1: print() vs return

```python
def add_print(a, b):
    print(a + b)

def add_return(a, b):
    return a + b

r1 = add_print(3, 4)
r2 = add_return(3, 4)
print("r1 =", r1, "| r2 * 2 =", r2 * 2)
```

```output
7
r1 = None | r2 * 2 = 14
```

### Example 2: Local Scope Does Not Mutate Outside Bindings

```python
rate = 10

def preview_bonus(amount):
    rate = 25
    return amount + rate

print("Bonus result:", preview_bonus(100))
print("Outer rate:", rate)
```

```output
Bonus result: 125
Outer rate: 10
```

### Example 3: Avoiding Mutable Default Arguments

```python
def add_tag(tag, tags=None):
    if tags is None:
        tags = []
    tags.append(tag)
    return tags

print(add_tag("python"))
print(add_tag("loops"))
```

```output
['python']
['loops']
```

If we had written `tags=[]`, the second call would have returned `['python', 'loops']` because both calls would share the exact same list object.

## Common Mistakes and How to Fix Them

1. **Printing instead of returning inside a helper function:** Later expressions like `total = calc_tax(100) + 5` crash with `TypeError: unsupported operand type(s) for +: 'NoneType' and 'int'`.
   - **Fix:** End calculation functions with `return result`, and let the caller decide when to `print()`.
2. **Expecting an assignment inside a function to modify a global variable:** Writing `count += 1` inside a function raises `UnboundLocalError` because Python treats any assigned name in the body as local.
   - **Fix:** Pass `count` in as an argument and `return count + 1`, then reassign `count = increment(count)`.
3. **Using `[]` or `{}` as default parameter values:** State leaks unpredictably between separate calls.
   - **Fix:** Use `param=None` in the signature and initialize a fresh list or dictionary inside the function body.

## Practice Questions

1. **What does the following function return when called with `square(5)`?**
   `def square(n): ans = n * n`

:::answer
It returns `None`. Because there is no `return ans` statement, Python implicitly returns `None` at the end of the function body.
:::

2. **Why does `def f(): x = x + 1` fail with `UnboundLocalError` even when `x = 10` exists outside `f`?**

:::answer
Because `x = ...` inside `f` marks `x` as a local variable throughout `f`'s body, so evaluating `x + 1` tries to read the local `x` before any local value has been assigned.
:::

3. **How should you define a function `record(item, bucket=...)` so each call without a second argument gets its own empty list?**

:::answer
Define `def record(item, bucket=None):` and add `if bucket is None: bucket = []` inside the function before appending `item`.
:::

## Summary

Use `return` so callers receive computed values rather than `None`, keep functions predictable by passing inputs and returning outputs instead of mutating globals, and default mutable parameters to `None`.
