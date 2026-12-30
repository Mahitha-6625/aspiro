# INNER, LEFT & RIGHT Joins

## What You Will Learn

By the end of this lesson, you will be able to:

- Combine related tables using `INNER JOIN`, `LEFT JOIN`, and `RIGHT JOIN`.
- Explain which rows are preserved and where `NULL` appears for each join type.
- Find unmatched records cleanly using the `LEFT JOIN ... WHERE right_table.id IS NULL` anti-join pattern.
- Avoid row-multiplication bugs and ambiguous column errors when joining tables.

## Understanding the Concept

Because relational schemas spread data across normalized tables, queries frequently reconnect them with **`JOIN ... ON`**. The join type controls what happens when a row in one table has no matching partner in the other table:

- **`INNER JOIN`:** Keeps **only** row pairs where the `ON` condition matches in **both** tables. Unmatched rows from either side are dropped.
- **`LEFT JOIN` (Left Outer Join):** Keeps **every** row from the left table (`FROM left_tbl`). If a matching right-table row exists, its columns appear; if none exists, right-table columns are filled with **`NULL`**.
- **`RIGHT JOIN` (Right Outer Join):** Keeps **every** row from the right table and fills unmatched left columns with `NULL`. (Most teams prefer `LEFT JOIN` by putting the anchor table first so queries read naturally top-to-bottom.)

Prefix shared column names like `id` with table aliases (`s.id`, `e.student_id`) to prevent ambiguity errors, and place right-table filters in `ON` rather than `WHERE` when you still want unmatched left rows.

## Code Examples

### Example 1: INNER JOIN vs LEFT JOIN on Students and Submissions

```sql
CREATE TABLE students (id INTEGER PRIMARY KEY, name TEXT);
CREATE TABLE submissions (id INTEGER PRIMARY KEY, student_id INTEGER, score INTEGER);

INSERT INTO students VALUES (1, 'Kiran'), (2, 'Neha'), (3, 'Ritika');
INSERT INTO submissions VALUES (10, 1, 92), (11, 2, 74);

SELECT s.name, sub.score
FROM students s
INNER JOIN submissions sub ON s.id = sub.student_id
ORDER BY s.id;
```

```output
name  | score
------+------
Kiran | 92
Neha  | 74
```

Notice `Ritika` disappears under `INNER JOIN`. Using `LEFT JOIN` keeps her row with `NULL` score:

```sql
CREATE TABLE students (id INTEGER PRIMARY KEY, name TEXT);
CREATE TABLE submissions (id INTEGER PRIMARY KEY, student_id INTEGER, score INTEGER);

INSERT INTO students VALUES (1, 'Kiran'), (2, 'Neha'), (3, 'Ritika');
INSERT INTO submissions VALUES (10, 1, 92), (11, 2, 74);

SELECT s.name, sub.score
FROM students s
LEFT JOIN submissions sub ON s.id = sub.student_id
ORDER BY s.id;
```

```output
name   | score
-------+------
Kiran  | 92
Neha   | 74
Ritika | NULL
```

### Example 2: Finding Unmatched Rows with LEFT JOIN + IS NULL

```sql
CREATE TABLE students (id INTEGER PRIMARY KEY, name TEXT);
CREATE TABLE submissions (id INTEGER PRIMARY KEY, student_id INTEGER, score INTEGER);

INSERT INTO students VALUES (1, 'Kiran'), (2, 'Neha'), (3, 'Ritika');
INSERT INTO submissions VALUES (10, 1, 92), (11, 2, 74);

SELECT s.id, s.name
FROM students s
LEFT JOIN submissions sub ON s.id = sub.student_id
WHERE sub.id IS NULL;
```

```output
id | name
---+-------
3  | Ritika
```

## Common Mistakes and How to Fix Them

1. **Filtering a `LEFT JOIN`'s right table in `WHERE`:** `WHERE sub.score >= 80` drops every `NULL` unmatched row, silently turning the query into an `INNER JOIN`.
   - **Fix:** Move right-table conditions into `ON` (`ON s.id = sub.student_id AND sub.score >= 80`).
2. **Joining without an `ON` condition:** Produces a Cartesian product pairing every row in both tables (`N * M` rows).
   - **Fix:** Always join on matching primary/foreign keys in `ON`.
3. **Chaining awkward `RIGHT JOIN`s:** Reverses reading order mid-query.
   - **Fix:** Start `FROM` with your main table and chain consistent `LEFT JOIN`s.

## Practice Questions

1. **What happens to a row from the left table in a `LEFT JOIN` when there are zero matching rows in the right table?**

:::answer
The left-table row stays in the result set, and every column selected from the right table is returned as `NULL`.
:::

2. **You run `SELECT c.title FROM courses c LEFT JOIN topics t ON c.id = t.course_id WHERE t.difficulty = 'beginner'`. Will courses with zero topics still appear?**

:::answer
No. For courses with zero topics, `t.difficulty` is `NULL`, so `WHERE t.difficulty = 'beginner'` fails and removes those courses. Moving `AND t.difficulty = 'beginner'` into the `ON` clause preserves them.
:::

3. **Write a join pattern to list all `topics` that currently have zero `resources`.**

:::answer
`SELECT t.id, t.title FROM topics t LEFT JOIN resources r ON t.id = r.topic_id WHERE r.id IS NULL;`
:::

## Summary

Use `INNER JOIN` when rows must exist on both sides, `LEFT JOIN` when all primary left-table rows must stay visible even without matches, and `LEFT JOIN ... WHERE right.id IS NULL` to spot missing child records.
