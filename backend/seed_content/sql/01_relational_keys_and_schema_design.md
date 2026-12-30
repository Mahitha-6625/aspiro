# Relational Keys & Schema Design

## What You Will Learn

By the end of this lesson, you will be able to:

- Define **Primary Keys** (`PRIMARY KEY`) and **Foreign Keys** (`FOREIGN KEY`) to link tables safely.
- Enforce **referential integrity** so child rows never point to missing parent records.
- Apply **normalization** principles to eliminate duplicate repeating data.
- Write clean `CREATE TABLE` statements with `NOT NULL`, `UNIQUE`, and `DEFAULT` constraints.

## Understanding the Concept

A relational database stores information in structured tables (rows and columns) connected by keys rather than cramming everything into one giant spreadsheet. Repeating a student's name and email on twenty enrollment rows wastes space and creates update bugs if an email changes in one row but not the others. Separating entities into focused tables solves this cleanly.

Two key constraints keep linked tables consistent:

- **Primary Key (`PRIMARY KEY`):** Uniquely identifies every row inside its own table. Every primary key value must be **unique** and **cannot be `NULL`**.
- **Foreign Key (`FOREIGN KEY`):** A column in a child table whose value must match an existing primary key in a parent table. Foreign keys enforce **referential integrity**—blocking invalid inserts (like enrolling a nonexistent student ID) and controlling what happens if a parent row is deleted (`ON DELETE CASCADE` or `RESTRICT`).

Good **schema design** (normalization) keeps one clear home for each fact: students live in `students`, courses live in `courses`, and enrollments live in a junction table linking `student_id` and `course_id` for a many-to-many relationship.

## Code Examples

### Example 1: Defining Parent and Child Tables with Keys

```sql
CREATE TABLE departments (
    dept_id INTEGER PRIMARY KEY,
    dept_name TEXT NOT NULL UNIQUE
);

CREATE TABLE instructors (
    inst_id INTEGER PRIMARY KEY,
    full_name TEXT NOT NULL,
    dept_id INTEGER NOT NULL,
    FOREIGN KEY (dept_id) REFERENCES departments(dept_id)
);

INSERT INTO departments (dept_id, dept_name) VALUES (1, 'Computer Science'), (2, 'Data Science');
INSERT INTO instructors (inst_id, full_name, dept_id) VALUES (10, 'Dr. Rao', 1), (11, 'Prof. Menon', 2);

SELECT i.full_name, d.dept_name
FROM instructors i
JOIN departments d ON i.dept_id = d.dept_id
ORDER BY i.inst_id;
```

```output
full_name   | dept_name
------------+-----------------
Dr. Rao     | Computer Science
Prof. Menon | Data Science
```

### Example 2: Many-to-Many Junction Table with Composite Uniqueness

```sql
CREATE TABLE students (
    id INTEGER PRIMARY KEY,
    email TEXT NOT NULL UNIQUE
);

CREATE TABLE courses (
    id INTEGER PRIMARY KEY,
    code TEXT NOT NULL UNIQUE
);

CREATE TABLE enrollments (
    id INTEGER PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    course_id INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    UNIQUE (student_id, course_id)
);

INSERT INTO students VALUES (1, 'kiran@example.com'), (2, 'sneha@example.com');
INSERT INTO courses VALUES (100, 'PY101'), (101, 'SQL301');
INSERT INTO enrollments VALUES (1, 1, 100), (2, 1, 101), (3, 2, 101);

SELECT s.email, c.code
FROM enrollments e
JOIN students s ON e.student_id = s.id
JOIN courses c ON e.course_id = c.id
ORDER BY e.id;
```

```output
email             | code
------------------+-------
kiran@example.com | PY101
kiran@example.com | SQL301
sneha@example.com | SQL301
```

## Common Mistakes and How to Fix Them

1. **Storing comma-separated IDs inside a single column (e.g., `'100,101'`):** Breaks foreign keys, indexing, and reliable joins.
   - **Fix:** Normalize repeating relationships into a separate child or junction table with one row per pair.
2. **Omitting `NOT NULL` or `UNIQUE` on natural identifiers like `email`:** Allows empty emails or accidental duplicate user accounts.
   - **Fix:** Mark required columns `NOT NULL` and unique fields `UNIQUE`.
3. **Leaving foreign key constraints un-enforced or missing child `ON DELETE` rules:** Orphan child rows remain after deleting a parent record, or parent deletion fails unexpectedly.
   - **Fix:** Declare `FOREIGN KEY (...) REFERENCES parent(id)` explicitly with the desired `ON DELETE` behavior.

## Practice Questions

1. **What two guarantees does a `PRIMARY KEY` constraint enforce on every row in a table?**

:::answer
Every value in the primary key column must be unique across all rows and cannot be `NULL`.
:::

2. **Why is a separate `enrollments` table better than adding `course_1_id, course_2_id` columns to `students`?**

:::answer
Fixed columns limit how many courses a student can take, waste `NULL` slots for lighter loads, and make querying across courses awkward. A junction table scales cleanly to any number of enrollments per student and allows `UNIQUE(student_id, course_id)` constraints.
:::

3. **If `orders.user_id` has a `FOREIGN KEY` referencing `users.id`, what happens when you try to insert an order with `user_id = 999` when user `999` does not exist?**

:::answer
The database rejects the `INSERT` with a foreign key constraint violation because `999` has no matching parent row in `users`.
:::

## Summary

Strong schemas give each entity its own table, identify rows with `PRIMARY KEY`, link related records with `FOREIGN KEY` constraints, and model many-to-many links cleanly via junction tables.
