# Variables & Numeric Operators

## What You Will Learn

By the end of this lesson, you will be able to:

- Create variables in Python and inspect how names bind dynamically to values.
- Distinguish between true division (`/`), floor division (`//`), and modulo (`%`).
- Predict how Python evaluates operator precedence and negative floor division.
- Avoid common numeric bugs in beginner programs such as unintended float conversions.

## Understanding the Concept

Think of a Python variable like a sticky label attached to an object sitting in memory rather than a rigid metal box. You do not need to declare a variable's type in advance; when you write `score = 42`, Python creates the integer object `42` and attaches the label `score` to it. If you later write `score = "A"`, Python simply moves the label `score` to the string `"A"`.

Working with numbers requires knowing how Python divides values, because Python offers two separate division operators:

- **True division (`/`)** always returns a floating-point number (`float`), even when both numbers divide evenly. For example, `10 / 2` produces `5.0`, not `5`.
- **Floor division (`//`)** divides and rounds down toward negative infinity to produce a whole-number quotient. For positive integers, it drops the decimal part (`5 // 2` is `2`).
- **Modulo (`%`)** returns the remainder left over after floor division (`5 % 2` is `1`).
- **Exponentiation (`**`)** raises a number to a power (`2 ** 3` is `8`).

Python evaluates expressions using standard mathematical order (PEMDAS): parentheses `()` first, then `**`, then multiplication/division/modulo (`*`, `/`, `//`, `%`) left to right, and finally addition/subtraction (`+`, `-`). Adding parentheses whenever an expression mixes operators makes your code easier to read and prevents subtle precedence bugs.

## Code Examples

### Example 1: Dynamic Binding and Reassignment

```python
items = 4
price = 12.50
total = items * price
print(type(items).__name__, type(price).__name__, total)

items = "four"
print(items)
```

```output
int float 50.0
four
```

### Example 2: True Division vs Floor Division vs Modulo

```python
minutes = 135
hours = minutes // 60
remaining = minutes % 60
exact_hours = minutes / 60

print(f"{hours} hr {remaining} min")
print(f"Exact hours: {exact_hours}")
print(f"Even division with /: {10 / 2}")
```

```output
2 hr 15 min
Exact hours: 2.25
Even division with /: 5.0
```

### Example 3: Precedence and Negative Floor Division

```python
print(2 + 3 * 4)
print((2 + 3) * 4)
print(-7 // 2)
print(-7 % 2)
```

```output
14
20
-4
1
```

Notice why `-7 // 2` evaluates to `-4`: `-7 / 2` is `-3.5`, and rounding *down* toward negative infinity gives `-4`, leaving a positive remainder `-7 - (-4 * 2) = 1`.

## Common Mistakes and How to Fix Them

1. **Expecting `/` to return an `int`:** Writing `idx = len(items) / 2` raises a `TypeError` when indexing `items[idx]` because `/` returns a `float`.
   - **Fix:** Use `idx = len(items) // 2` whenever you need an integer index or whole-number count.
2. **Assuming `//` truncates toward zero on negative numbers:** Beginners expect `-7 // 2` to be `-3`.
   - **Fix:** Remember `//` floors toward negative infinity; use `int(-7 / 2)` only if you specifically want truncation toward zero.
3. **Writing `2x` instead of `2 * x` or using `^` for exponents:** Python requires explicit multiplication with `*`, and `^` performs bitwise XOR, not exponentiation.
   - **Fix:** Write `2 * x` and `x ** 2`.

## Practice Questions

1. **What does the expression `9 / 3 + 7 // 3` evaluate to, and what is its data type?**

:::answer
It evaluates to `5.0` (`float`). First `9 / 3` returns `3.0` (`float`) and `7 // 3` returns `2` (`int`). Adding a `float` and an `int` produces `5.0`.
:::

2. **A script has `total_seconds = 367`. How do you compute full minutes and leftover seconds using numeric operators?**

:::answer
Use `mins = total_seconds // 60` (which equals `6`) and `secs = total_seconds % 60` (which equals `7`).
:::

3. **Why does `x = 10; y = x; x = 20` leave `y` equal to `10`?**

:::answer
Integers are immutable objects. Assigning `x = 20` rebinds the label `x` to a brand-new `20` object, while the label `y` continues pointing to the original `10` object.
:::

## Summary

Python variables bind labels dynamically to values without upfront type declarations. Use `/` when you need decimal precision, `//` and `%` when splitting whole quantities, and parentheses to make operator order unmistakable.
