# Hash Tables: Dictionaries & Sets

## What You Will Learn

By the end of this lesson, you will be able to:

- Explain how **hash tables** power Python `dict` and `set` for `O(1)` average lookup.
- State which data types can serve as dictionary keys or set elements (hashable types).
- Solve frequency-counting and deduplication problems in linear `O(n)` time.
- Avoid common key errors by using `.get()` cleanly.

## Understanding the Concept

Imagine looking up a student record in a huge filing cabinet. Searching an unsorted stack of folders one by one takes `O(n)` time. A **hash table** avoids searching altogether: it runs the key through a mathematical **hash function** that immediately turns the key into a slot index in an internal array. Thanks to direct addressing, Python dictionaries (`dict`) and sets (`set`) perform lookups, insertions, and membership tests in **`O(1)` average time**.

Because hash tables depend on a key's hash value never changing after insertion, keys in a `dict` and items in a `set` must be **hashable** (immutable):

- Valid keys: `int`, `float`, `str`, `bool`, and a `tuple` containing only immutable values.
- Invalid keys: `list`, `dict`, and `set`—trying to use a list as a key raises `TypeError: unhashable type: 'list'`.

A **`dict`** stores `key -> value` pairs (and preserves insertion order in Python 3.7+), while a **`set`** stores unique keys only—ideal for deduplication and fast membership checks.

## Code Examples

### Example 1: Frequency Counting with a Dictionary

```python
words = ["sql", "python", "sql", "trees", "python", "sql"]
counts = {}
for w in words:
    counts[w] = counts.get(w, 0) + 1

for word, freq in counts.items():
    print(f"{word}: {freq}")
```

```output
sql: 3
python: 2
trees: 1
```

### Example 2: Fast Deduplication and Set Operations

```python
cohort_a = [101, 102, 103, 102, 101]
cohort_b = [103, 104, 105]

unique_a = set(cohort_a)
both = sorted(unique_a & set(cohort_b))
only_a = sorted(unique_a - set(cohort_b))

print("Unique A:", sorted(unique_a))
print("In both:", both)
print("Only A:", only_a)
```

```output
Unique A: [101, 102, 103]
In both: [103]
Only A: [101, 102]
```

### Example 3: O(n) Two-Sum Lookup Using a Hash Map

```python
def two_sum_indices(nums, target):
    seen = {}
    for i, val in enumerate(nums):
        needed = target - val
        if needed in seen:
            return (seen[needed], i)
        seen[val] = i
    return None

print(two_sum_indices([2, 7, 11, 15], 9))
print(two_sum_indices([3, 5, 8], 10))
```

```output
(0, 1)
None
```

## Common Mistakes and How to Fix Them

1. **Indexing a missing dictionary key directly with `d[key]`:** Raises a `KeyError` and crashes the program when the key does not exist yet.
   - **Fix:** Use `d.get(key, default_value)` when reading, or `collections.Counter` / `collections.defaultdict` when aggregating counts or lists.
2. **Writing `{}` expecting an empty set:** In Python, `{}` creates an empty **`dict`**, not a `set`. Calling `.add()` on `{}` fails with `AttributeError`.
   - **Fix:** Always initialize an empty set with `set()`, never `{}`.
3. **Using a mutable `list` as a dictionary key or set element:** Python raises `TypeError: unhashable type: 'list'`.
   - **Fix:** Convert coordinate pairs or composite keys into a `tuple`, such as `seen.add((row, col))`.

## Practice Questions

1. **Why is `if target in my_set:` dramatically faster than `if target in my_list:` when checking 100,000 items?**

:::answer
A `set` computes the hash of `target` to jump directly to its bucket in `O(1)` average time, whereas a `list` performs a sequential `O(n)` scan through elements.
:::

2. **What happens if you run `s = {}; s.add(10)` in Python, and why?**

:::answer
It raises `AttributeError: 'dict' object has no attribute 'add'`, because `{}` creates an empty dictionary; an empty set must be created with `set()`.
:::

3. **Can `(1, 2)` be a key in a Python dictionary? What about `([1, 2], 3)`?**

:::answer
`(1, 2)` is valid because it is a tuple of immutable integers. `([1, 2], 3)` raises `TypeError: unhashable type: 'list'` because it contains a mutable list inside the tuple.
:::

## Summary

Dictionaries and sets use hash tables to support `O(1)` average lookup, insertion, and membership checking. Use `.get()` to avoid `KeyError`, initialize empty sets with `set()`, and always choose immutable hashable keys such as strings, integers, or tuples.
