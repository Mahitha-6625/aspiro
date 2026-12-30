# Strings & Immutability

## What You Will Learn

By the end of this lesson, you will be able to:

- Explain what string immutability means in Python.
- Capture and reuse the new strings returned by methods like `.strip()`, `.upper()`, and `.replace()`.
- Extract substrings cleanly using zero-based indexing and slice notation `[start:stop:step]`.
- Format dynamic messages cleanly with f-strings.

## Understanding the Concept

A Python string (`str`) is an ordered sequence of characters, and **every string is immutable**. Once a string object is created in memory, none of its characters can ever be modified in place. If you try `word[0] = "H"`, Python raises a `TypeError`.

Because strings cannot change in place, every string transformation method—such as `.upper()`, `.lower()`, `.strip()`, and `.replace()`—creates and **returns a brand-new string** while leaving the original variable completely untouched. If you want the updated text to stick, you must assign that returned string back to a variable (for example, `name = name.strip()`).

Strings support **indexing** and **slicing**:

- Positive indices start at `0` from the left (`s[0]` is the first character).
- Negative indices count backward from the right (`s[-1]` is the last character).
- Slicing `s[start:stop:step]` returns a new substring starting at `start` up to (but excluding) `stop`, moving by `step`. Like `range()`, the `stop` index is always excluded. Omitting `start` begins at the start, omitting `stop` goes through the end, and a step of `-1` reverses the string (`s[::-1]`).

For building readable output, Python **f-strings** (`f"Hello, {name}"`) evaluate variables and expressions inside curly braces directly inside the string literal.

## Code Examples

### Example 1: Immutability and Rebinding Return Values

```python
greeting = "  hello python  "
greeting.upper()
print("Unchanged:", repr(greeting))

cleaned = greeting.strip().title()
print("Updated:", repr(cleaned))
```

```output
Unchanged: '  hello python  '
Updated: 'Hello Python'
```

### Example 2: Indexing and Slicing Substrings

```python
code = "ASPIRO-101"
print("First char:", code[0], "| Last char:", code[-1])
print("Prefix:", code[:6])
print("Number:", code[7:])
print("Reversed prefix:", code[:6][::-1])
```

```output
First char: A | Last char: 1
Prefix: ASPIRO
Number: 101
Reversed prefix: ORIPSA
```

### Example 3: Splitting, Joining, and f-Strings

```python
raw = "python, sql , lists"
parts = [item.strip().upper() for item in raw.split(",")]
joined = " | ".join(parts)
print(f"Topics ({len(parts)}): {joined}")
```

```output
Topics (3): PYTHON | SQL | LISTS
```

## Common Mistakes and How to Fix Them

1. **Ignoring the return value of a string method:** Calling `s.replace(" ", "_")` alone discards the modified string, so `print(s)` prints the original string.
   - **Fix:** Assign the result: `s = s.replace(" ", "_")`.
2. **Expecting the slice stop index to be included:** Writing `"abcdef"[1:3]` thinking index `3` (`'d'`) is included returns only `"bc"`.
   - **Fix:** Add `1` to the inclusive end index when slicing forward: `"abcdef"[1:4]` gives `"bcd"`.
3. **Concatenating strings and numbers with `+`:** Writing `"Score: " + 95` raises a `TypeError`.
   - **Fix:** Use an f-string (`f"Score: {95}"`) or explicitly convert with `str(95)`.

## Practice Questions

1. **What does the following snippet print?**
   `word = "data"; word.upper(); print(word)`

:::answer
It prints `data`. Strings are immutable, so `word.upper()` creates `"DATA"` and discards it because it was never assigned back to `word`.
:::

2. **Given `text = "programming"`, what does `text[3:7]` return?**

:::answer
It returns `"gram"`. Index `3` is `'g'`, `4` is `'r'`, `5` is `'a'`, `6` is `'m'`, and index `7` is excluded.
:::

3. **How do you remove extra whitespace from both ends of `user_input` and replace internal spaces with hyphens in one line?**

:::answer
Write `slug = user_input.strip().replace(" ", "-")`.
:::

## Summary

Python strings never mutate in place—always store or return the new string created by methods like `.strip()`, `.upper()`, and `.replace()`. Use half-open slices `[start:stop]` and f-strings for concise, readable text processing.
