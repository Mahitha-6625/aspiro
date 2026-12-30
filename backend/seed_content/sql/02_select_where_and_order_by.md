# SELECT, WHERE & ORDER BY

## What You Will Learn

By the end of this lesson, you will be able to:

- Retrieve specific columns and deduplicate rows with `SELECT` and `SELECT DISTINCT`.
- Filter rows accurately with `WHERE`, `AND`, `OR`, `IN`, and `BETWEEN`.
- Handle missing values properly using `IS NULL` and `IS NOT NULL` instead of `= NULL`.
- Sort and paginate results cleanly with `ORDER BY` and `LIMIT`.

## Understanding the Concept

Most SQL work begins with reading rows cleanly using `SELECT`. Rather than fetching every column with `SELECT *`, specifying exact column names reduces network transfer and keeps reports predictable when schemas evolve.

When reading a SQL query, remember that **logical execution order differs from written order**:

1. `FROM` chooses the table(s)
2. `WHERE` filters individual rows
3. `SELECT` computes the output columns (and `DISTINCT` removes duplicate result rows)
4. `ORDER BY` sorts the surviving rows (`ASC` ascending by default, `DESC` descending)
5. `LIMIT` keeps only the first `N` sorted rows

One of the most frequent SQL traps involves **`NULL`**. In SQL, `NULL` means *unknown or missing*—not zero and not an empty string. Comparing anything with `= NULL` or `<> NULL` evaluates to **unknown** (neither true nor false), so `WHERE score = NULL` matches **zero rows**! Always use `IS NULL` or `IS NOT NULL`. Similarly, wrap `OR` branches inside parentheses whenever mixing `AND` and `OR`, because `AND` binds more tightly than `OR`.

## Code Examples

### Example 1: Filtering with WHERE, AND, OR, and Sorting

```sql
CREATE TABLE quizzes (
    id INTEGER PRIMARY KEY,
    topic TEXT,
    score INTEGER,
    passed INTEGER
);

INSERT INTO quizzes VALUES
    (1, 'Variables', 90, 1),
    (2, 'Loops', 55, 0),
    (3, 'Functions', 82, 1),
    (4, 'Strings', 90, 1);

SELECT topic, score
FROM quizzes
WHERE passed = 1 AND score >= 80
ORDER BY score DESC, topic ASC;
```

```output
topic     | score
----------+------
Strings   | 90
Variables | 90
Functions | 82
```

### Example 2: Filtering NULL Correctly with IS NULL

```sql
CREATE TABLE learners (
    id INTEGER PRIMARY KEY,
    name TEXT,
    mentor_name TEXT
);

INSERT INTO learners VALUES
    (1, 'Kiran', 'Dr. Rao'),
    (2, 'Neha', NULL),
    (3, 'Arjun', NULL);

SELECT id, name
FROM learners
WHERE mentor_name IS NULL
ORDER BY id;
```

```output
id | name
---+------
2  | Neha
3  | Arjun
```

### Example 3: DISTINCT and LIMIT for Top Values

```sql
CREATE TABLE attempts (
    id INTEGER PRIMARY KEY,
    course TEXT,
    score INTEGER
);

INSERT INTO attempts VALUES
    (1, 'Python', 85),
    (2, 'SQL', 92),
    (3, 'Python', 95),
    (4, 'SQL', 78);

SELECT DISTINCT course
FROM attempts
ORDER BY course ASC
LIMIT 2;
```

```output
course
------
Python
SQL
```

## Common Mistakes and How to Fix Them

1. **Writing `WHERE col = NULL` or `WHERE col != NULL`:** Always evaluates to unknown and drops rows silently.
   - **Fix:** Write `WHERE col IS NULL` or `WHERE col IS NOT NULL`.
2. **Mixing `AND` and `OR` without parentheses:** Writing `WHERE course = 'SQL' AND tier = 'strong' OR tier = 'average'` applies `AND` only to `'strong'` and returns average students from *all* courses!
   - **Fix:** Group conditions explicitly: `WHERE course = 'SQL' AND (tier = 'strong' OR tier = 'average')` or `WHERE course = 'SQL' AND tier IN ('strong', 'average')`.
3. **Using `LIMIT` without `ORDER BY`:** Without an explicit `ORDER BY`, databases return rows in arbitrary physical order that can shift between runs.
   - **Fix:** Always pair `LIMIT` with a deterministic `ORDER BY`.

## Practice Questions

1. **Why does `SELECT * FROM users WHERE deleted_at = NULL` always return an empty result set?**

:::answer
In SQL three-valued logic, `NULL` represents an unknown value, so `deleted_at = NULL` evaluates to `UNKNOWN` rather than `TRUE`—even when `deleted_at` is `NULL`. Use `WHERE deleted_at IS NULL`.
:::

2. **In what order does SQL evaluate `ORDER BY`, `WHERE`, `LIMIT`, and `FROM`?**

:::answer
`FROM` runs first, then `WHERE` filters rows, then `SELECT` shapes columns, then `ORDER BY` sorts the remaining rows, and finally `LIMIT` trims the output.
:::

3. **How would you select the 3 highest-scoring distinct scores from an `exam_results` table?**

:::answer
Use `SELECT DISTINCT score FROM exam_results ORDER BY score DESC LIMIT 3;`.
:::

## Summary

Choose exact columns with `SELECT`, guard missing values with `IS NULL` / `IS NOT NULL`, group `AND`/`OR` predicates with parentheses, and always pair `LIMIT` with `ORDER BY` for predictable top-N queries.
