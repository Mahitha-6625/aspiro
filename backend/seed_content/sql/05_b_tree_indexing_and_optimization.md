# B-Tree Indexing & Optimization

## What You Will Learn

By the end of this lesson, you will be able to:

- Explain how a **B-Tree index** speeds up lookups from an `O(n)` table scan to `O(log n)`.
- Inspect query execution plans to verify whether an index is actually used.
- Apply the **leftmost prefix rule** when designing composite multi-column indexes.
- Balance faster reads against slower writes and extra storage overhead.

## Understanding the Concept

Without an index, finding `WHERE email = 'kiran@example.com'` requires a **full table scan** (`O(n)`). On millions of rows, repeated full scans slow down every request.

A **B-Tree index** stores a sorted, balanced search tree mapping key values directly to row pointers, cutting lookup work to **`O(log n)`** steps. Because B-Tree keys stay sorted, indexes speed up equality checks (`=`), range filters (`BETWEEN`, `>`), prefix searches (`LIKE 'py%'`), `JOIN` foreign keys, and pre-sorted `ORDER BY` clauses.

Composite indexes like `INDEX idx_course_student (course_id, student_id)` obey the **leftmost prefix rule** (sorted by `course_id`, then `student_id`): filters on `course_id` alone or `(course_id, student_id)` use the index, whereas filtering by `student_id` alone cannot. Keep in mind that indexes add minor overhead to writes (`INSERT`, `UPDATE`, `DELETE`) and use disk space, so index selectively.

## Code Examples

### Example 1: Creating an Index and Inspecting a Query Plan

```sql
CREATE TABLE enrollments (
    id INTEGER PRIMARY KEY,
    course_id INTEGER NOT NULL,
    student_id INTEGER NOT NULL,
    status TEXT NOT NULL
);

CREATE INDEX idx_enroll_course_student
ON enrollments (course_id, student_id);

INSERT INTO enrollments VALUES (1, 10, 101, 'active'), (2, 10, 102, 'active');

EXPLAIN QUERY PLAN
SELECT id, status
FROM enrollments
WHERE course_id = 10 AND student_id = 102;
```

```output
id | parent | notused | detail
---+--------+---------+----------------------------------------------------------------------------------------
3  | 0      | 0       | SEARCH enrollments USING INDEX idx_enroll_course_student (course_id=? AND student_id=?)
```

### Example 2: Leftmost Prefix Rule in Action

```sql
CREATE TABLE results (
    id INTEGER PRIMARY KEY,
    course_id INTEGER NOT NULL,
    student_id INTEGER NOT NULL,
    score INTEGER NOT NULL
);

CREATE INDEX idx_res_cs ON results (course_id, student_id);

EXPLAIN QUERY PLAN
SELECT id, score FROM results WHERE student_id = 102;
```

```output
id | parent | notused | detail
---+--------+---------+-------------
2  | 0      | 0       | SCAN results
```

Notice that querying `student_id` alone falls back to `SCAN results` because `student_id` is the second column in `(course_id, student_id)`.

### Example 3: Writing Index-Friendly Predicates

```sql
CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT);
CREATE INDEX idx_users_email ON users (email);
INSERT INTO users VALUES (1, 'kiran@example.com'), (2, 'neha@example.com');

EXPLAIN QUERY PLAN
SELECT id FROM users WHERE email = 'kiran@example.com';
```

```output
id | parent | notused | detail
---+--------+---------+------------------------------------------------------------
2  | 0      | 0       | SEARCH users USING COVERING INDEX idx_users_email (email=?)
```

## Common Mistakes and How to Fix Them

1. **Wrapping an indexed column inside a function in `WHERE`:** Writing `WHERE LOWER(email) = 'kiran@example.com'` or `WHERE YEAR(created_at) = 2026` disables the regular B-Tree index and triggers a full table scan.
   - **Fix:** Normalize stored values on insert (store lowercase emails) or write range comparisons like `created_at >= '2026-01-01' AND created_at < '2027-01-01'`.
2. **Expecting `(col_a, col_b)` to speed up `WHERE col_b = 5`:** Violates the leftmost prefix rule.
   - **Fix:** Put equality/high-selectivity leading filter columns first, or add a separate index on `col_b` if frequently queried alone.
3. **Over-indexing write-heavy logging tables:** Creating 10 indexes slows down bulk inserts noticeably.
   - **Fix:** Index primary keys, foreign keys, and confirmed slow query predicates verified via `EXPLAIN`.

## Practice Questions

1. **With `CREATE INDEX idx_ab ON logs (user_id, created_at)`, which query cannot use `idx_ab` efficiently: `WHERE user_id = 7`, `WHERE user_id = 7 AND created_at >= '2026-01-01'`, or `WHERE created_at >= '2026-01-01'`?**

:::answer
`WHERE created_at >= '2026-01-01'` cannot use the B-Tree index efficiently because `user_id` is omitted, breaking the leftmost prefix rule.
:::

2. **Why does `WHERE LOWER(username) = 'ananya'` bypass a standard index on `username`?**

:::answer
The B-Tree stores raw `username` values, not precomputed `LOWER(username)` results, so the engine must evaluate `LOWER()` on every row via a table scan. Store normalized lowercase values or query directly without wrapping the column.
:::

3. **Why shouldn't you blindly add an index to every single column in a table?**

:::answer
Each additional index consumes storage and forces the database to update extra B-Tree structures on every `INSERT`, `UPDATE`, and `DELETE`, slowing down writes.
:::

## Summary

B-Tree indexes cut query lookups from `O(n)` scans to `O(log n)` tree searches and accelerate sorting and joins. Design composite indexes around the leftmost prefix rule, keep indexed columns unwrapped in `WHERE`, and verify plans with `EXPLAIN`.
