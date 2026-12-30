# GROUP BY, Aggregates & HAVING

## What You Will Learn

By the end of this lesson, you will be able to:

- Summarize sets of rows using `COUNT`, `SUM`, `AVG`, `MIN`, and `MAX`.
- Group rows per category cleanly with `GROUP BY`.
- Distinguish between `COUNT(*)` and `COUNT(column)` when `NULL` values exist.
- Choose accurately between `WHERE` (row filter) and `HAVING` (group filter).

## Understanding the Concept

Instead of returning every individual row, analytical queries compress groups of rows into summary statistics using **aggregate functions**: `COUNT`, `SUM`, `AVG`, `MIN`, and `MAX`. When paired with **`GROUP BY`**, SQL puts all rows sharing the same grouping column value into one bucket and calculates one summary row per bucket.

Two rules trip up beginners most often:

1. **`WHERE` vs `HAVING`:** `WHERE` runs **before** grouping and filters individual rows (for example, ignoring unsubmitted drafts). `HAVING` runs **after** grouping and filters whole groups based on an aggregate result (for example, keeping only courses with `COUNT(*) >= 5` students). Putting an aggregate like `WHERE AVG(score) > 80` raises a SQL syntax error because averages do not exist yet at `WHERE` time!
2. **`COUNT(*)` vs `COUNT(col)`:** `COUNT(*)` counts **every row** in a group, including rows where columns are `NULL`. `COUNT(col)` counts only rows where `col IS NOT NULL`. Also note that `AVG(col)` ignores `NULL` values in its denominator rather than treating `NULL` as `0`.

Finally, every non-aggregated column appearing in `SELECT` must also appear in `GROUP BY` so SQL knows which unique bucket each row represents.

## Code Examples

### Example 1: Summarizing Scores Per Course with GROUP BY and HAVING

```sql
CREATE TABLE results (id INTEGER PRIMARY KEY, course TEXT, score INTEGER);
INSERT INTO results VALUES
    (1, 'Python', 90),
    (2, 'Python', 80),
    (3, 'SQL', 95),
    (4, 'SQL', 85),
    (5, 'SQL', 90),
    (6, 'Trees', 60);

SELECT course,
       COUNT(*) AS attempts,
       ROUND(AVG(score), 1) AS avg_score
FROM results
WHERE score >= 60
GROUP BY course
HAVING COUNT(*) >= 2
ORDER BY avg_score DESC;
```

```output
course | attempts | avg_score
-------+----------+----------
SQL    | 3        | 90.0
Python | 2        | 85.0
```

### Example 2: COUNT(*) vs COUNT(column) With NULL Values

```sql
CREATE TABLE enrollments (id INTEGER PRIMARY KEY, course TEXT, feedback TEXT);
INSERT INTO enrollments VALUES
    (1, 'SQL', 'Great'),
    (2, 'SQL', NULL),
    (3, 'SQL', 'Helpful');

SELECT course,
       COUNT(*) AS total_students,
       COUNT(feedback) AS feedback_submitted
FROM enrollments
GROUP BY course;
```

```output
course | total_students | feedback_submitted
-------+----------------+-------------------
SQL    | 3              | 2
```

### Example 3: Combining LEFT JOIN and COUNT(child.id)

```sql
CREATE TABLE courses (id INTEGER PRIMARY KEY, title TEXT);
CREATE TABLE topics (id INTEGER PRIMARY KEY, course_id INTEGER);
INSERT INTO courses VALUES (1, 'Python'), (2, 'Empty Course');
INSERT INTO topics VALUES (10, 1), (11, 1);

SELECT c.title, COUNT(t.id) AS topic_count
FROM courses c
LEFT JOIN topics t ON c.id = t.course_id
GROUP BY c.id, c.title
ORDER BY c.id;
```

```output
title        | topic_count
-------------+------------
Python       | 2
Empty Course | 0
```

Notice why `COUNT(t.id)` returned `0` for `Empty Course`: `COUNT(*)` would have mistakenly counted the `NULL`-padded row as `1`!

## Common Mistakes and How to Fix Them

1. **Filtering aggregates in `WHERE`:** Writing `WHERE COUNT(*) > 3` causes an error (`misuse of aggregate` or invalid use of group function).
   - **Fix:** Filter raw rows in `WHERE`, aggregate in `GROUP BY`, and filter group totals in `HAVING`.
2. **Selecting non-grouped columns alongside aggregates:** Writing `SELECT student_id, course, AVG(score) FROM results GROUP BY course` fails strict SQL (`ONLY_FULL_GROUP_BY`) because `student_id` differs inside a course bucket.
   - **Fix:** Include all un-aggregated `SELECT` columns in `GROUP BY` or wrap them in an aggregate function.
3. **Using `COUNT(*)` after a `LEFT JOIN` to count child records:** Counts `1` even when zero child rows matched.
   - **Fix:** Count the child table's non-null primary key: `COUNT(child.id)`.

## Practice Questions

1. **What is the difference between filtering in `WHERE` and filtering in `HAVING`?**

:::answer
`WHERE` filters individual rows *before* `GROUP BY` forms groups, whereas `HAVING` filters whole groups *after* `GROUP BY` and aggregate functions (`COUNT`, `AVG`, `SUM`) are computed.
:::

2. **A table has 5 rows in `'SQL'`, and 2 of them have `score = NULL`. What do `COUNT(*)` and `COUNT(score)` return?**

:::answer
`COUNT(*)` returns `5` (counts all rows), while `COUNT(score)` returns `3` (counts only non-`NULL` `score` values).
:::

3. **Why should you write `COUNT(t.id)` instead of `COUNT(*)` when counting topics per course after a `LEFT JOIN`?**

:::answer
Because `LEFT JOIN` produces one row with `t.id = NULL` for courses with no topics. `COUNT(*)` counts that `NULL`-padded row as `1`, while `COUNT(t.id)` ignores `NULL` and correctly returns `0`.
:::

## Summary

Use `GROUP BY` with aggregate functions to collapse detail rows into per-group metrics. Filter rows before grouping with `WHERE`, filter aggregates after grouping with `HAVING`, and count child IDs carefully with `COUNT(col)` when `NULL`s are present.
