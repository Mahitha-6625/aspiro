import argparse
import hashlib
import json
import os
import secrets
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

_SHELL_PRODUCTION = any(
    os.environ.get(var, "").strip().lower() == "production"
    for var in ("FLASK_ENV", "APP_ENV", "ENV")
)

from app import create_app
from extensions import db
from models.curriculum import Course, Topic, Resource
from models.evaluation import Assessment, Examination, Question, Result
from models.learning import Progress, CodeSubmission
from models.user import User, StudentProfile, TeacherProfile
from services.code_sandbox import execute_code, evaluate_code_against_tests
from services.rag_service import rag_index
from services.recommendation_engine import generate_study_path

try:
    from models.misconception import MisconceptionDiagnosis
    from services.misconception_catalog import MISCONCEPTION_BY_KEY, UNSURE_FALLBACK
    HAS_MISCONCEPTIONS = True
except ImportError:
    HAS_MISCONCEPTIONS = False


SEED_CONTENT_DIR = Path(__file__).resolve().parent / "seed_content"
SEED_HASH_MANIFEST = SEED_CONTENT_DIR / ".note_history.json"

TOPIC_NOTE_FILES = {
    ("SEED-PY101", "Variables & Numeric Operators"): "python_basics/01_variables_and_numeric_operators.md",
    ("SEED-PY101", "Control Flow & range() Loops"): "python_basics/02_control_flow_and_range_loops.md",
    ("SEED-PY101", "Functions, Return Values & Scope"): "python_basics/03_functions_return_values_and_scope.md",
    ("SEED-PY101", "Strings & Immutability"): "python_basics/04_strings_and_immutability.md",
    ("SEED-PY101", "Lists, Aliasing & Safe Iteration"): "python_basics/05_lists_aliasing_and_safe_iteration.md",
    ("SEED-DS201", "Lists, Complexity & Big-O"): "data_structures/01_lists_complexity_and_big_o.md",
    ("SEED-DS201", "Hash Tables: Dictionaries & Sets"): "data_structures/02_hash_tables_dictionaries_and_sets.md",
    ("SEED-DS201", "Stacks & Queues with deque"): "data_structures/03_stacks_and_queues_with_deque.md",
    ("SEED-DS201", "Recursion & Call Stack"): "data_structures/04_recursion_and_call_stack.md",
    ("SEED-DS201", "Binary Search Trees"): "data_structures/05_binary_search_trees.md",
    ("SEED-SQL301", "Relational Keys & Schema Design"): "sql/01_relational_keys_and_schema_design.md",
    ("SEED-SQL301", "SELECT, WHERE & ORDER BY"): "sql/02_select_where_and_order_by.md",
    ("SEED-SQL301", "INNER, LEFT & RIGHT Joins"): "sql/03_inner_left_and_right_joins.md",
    ("SEED-SQL301", "GROUP BY, Aggregates & HAVING"): "sql/04_group_by_aggregates_and_having.md",
    ("SEED-SQL301", "B-Tree Indexing & Optimization"): "sql/05_b_tree_indexing_and_optimization.md",
}


def _note_hash(text: str) -> str:
    normalized = (text or "").replace("\r\n", "\n").strip()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def _load_note_history(manifest_path: Path | None = None) -> dict:
    path = manifest_path or SEED_HASH_MANIFEST
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {}


def _save_note_history(history: dict, manifest_path: Path | None = None) -> None:
    path = manifest_path or SEED_HASH_MANIFEST
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(history, indent=2, sort_keys=True), encoding="utf-8")


def _resolve_topic_note(
    course_code: str,
    t_spec: dict,
    content_dir: Path | None = None,
) -> tuple[str, bool]:
    base_dir = content_dir or SEED_CONTENT_DIR
    rel_path = TOPIC_NOTE_FILES.get((course_code, t_spec["title"]))
    if rel_path:
        md_path = base_dir / rel_path
        if md_path.exists():
            return md_path.read_text(encoding="utf-8").strip(), True
    return t_spec["notes"], False


TEACHER_SPECS = [
    {
        "email": "teacher1@example.com",
        "full_name": "Dr. Ananya Rao",
        "department": "Computer Science",
        "specialization": "Python Programming & Algorithms",
    },
    {
        "email": "teacher2@example.com",
        "full_name": "Prof. Vikram Menon",
        "department": "Data Engineering",
        "specialization": "Data Structures & Relational Databases",
    },
]

STUDENT_TIERS = [
    # Strong (5)
    ("student01@example.com", "Kiran Deshmukh", "strong", "advanced", "hands-on", ["Python", "Data Structures", "SQL"]),
    ("student02@example.com", "Sneha Iyer", "strong", "intermediate", "reading", ["Python", "SQL", "Algorithms"]),
    ("student03@example.com", "Rohan Kulkarni", "strong", "advanced", "hands-on", ["Data Structures", "Trees", "Graphs"]),
    ("student04@example.com", "Meera Pillai", "strong", "intermediate", "video", ["SQL", "Joins", "Indexing"]),
    ("student05@example.com", "Aditya Verma", "strong", "advanced", "mixed", ["Python", "Recursion", "SQL"]),
    # Average (5)
    ("student06@example.com", "Neha Kapoor", "average", "intermediate", "hands-on", ["Python", "Lists"]),
    ("student07@example.com", "Arjun Reddy", "average", "beginner", "video", ["Python", "SQL"]),
    ("student08@example.com", "Divya Joshi", "average", "intermediate", "reading", ["Data Structures", "Stacks"]),
    ("student09@example.com", "Karthik Bhat", "average", "beginner", "mixed", ["SQL", "Joins"]),
    ("student10@example.com", "Pooja Shetty", "average", "intermediate", "hands-on", ["Python", "Functions"]),
    # Struggling (5)
    ("student11@example.com", "Siddharth Jain", "struggling", "beginner", "hands-on", ["Python", "Control Flow"]),
    ("student12@example.com", "Anjali Das", "struggling", "beginner", "video", ["Python", "Lists"]),
    ("student13@example.com", "Varun Gupta", "struggling", "beginner", "reading", ["SQL", "SELECT"]),
    ("student14@example.com", "Ritika Sen", "struggling", "beginner", "mixed", ["Data Structures", "Dictionaries"]),
    ("student15@example.com", "Nikhil Tiwari", "struggling", "beginner", "hands-on", ["Python", "Scope"]),
]

COURSE_SPECS = [
    {
        "code": "SEED-PY101",
        "title": "Python Basics",
        "description": "Core Python syntax, control flow, functions, strings, and list fundamentals.",
        "category": "Programming",
        "difficulty": "beginner",
        "teacher_email": "teacher1@example.com",
        "topics": [
            {
                "order": 1,
                "title": "Variables & Numeric Operators",
                "difficulty": "beginner",
                "minutes": 25,
                "tags": ["Python", "Variables", "Division"],
                "notes": (
                    "Python variables bind names dynamically to objects. True division `/` always returns a float "
                    "(for example, `5 / 2 == 2.5`), while floor division `//` returns the floored integer (`5 // 2 == 2`)."
                ),
                "resources": [
                    ("Python Variables & Division Notes", "notes", "Use `/` for exact floating-point division and `//` for integer floor division. Remember `%` returns the remainder."),
                    ("Operator Practice Guide", "notes", "Practice predicting the output of mixed `/` and `//` expressions before running them in Python."),
                ],
            },
            {
                "order": 2,
                "title": "Control Flow & range() Loops",
                "difficulty": "beginner",
                "minutes": 30,
                "tags": ["Python", "Loops", "Control Flow"],
                "prereq_orders": [1],
                "notes": (
                    "`range(n)` generates integers from `0` up to `n - 1` (upper bound excluded). "
                    "In boolean conditions, write `x == 1 or x == 2` explicitly because `x == 1 or 2` evaluates `2` as truthy."
                ),
                "resources": [
                    ("Understanding range() Bounds", "notes", "`range(4)` yields `0, 1, 2, 3`. To include `n`, use `range(1, n + 1)`."),
                    ("Boolean Precedence Checklist", "notes", "Never write `x == 1 or 2`. Both sides of `or` must be complete comparisons."),
                ],
            },
            {
                "order": 3,
                "title": "Functions, Return Values & Scope",
                "difficulty": "beginner",
                "minutes": 35,
                "tags": ["Python", "Functions", "Scope"],
                "prereq_orders": [2],
                "notes": (
                    "`print()` writes text to stdout and returns `None`; use `return` to send values back to callers. "
                    "Assigning a variable inside a function creates a local variable unless declared `global` or returned."
                ),
                "resources": [
                    ("print() vs return Explained", "notes", "A function without a `return` statement implicitly returns `None`. Capturing `res = f()` when `f` only prints stores `None`."),
                    ("LEGB Scope & Mutable Defaults", "notes", "Avoid mutable default parameters like `def f(x, lst=[])`; default to `None` and initialize `lst = []` inside the body."),
                ],
            },
            {
                "order": 4,
                "title": "Strings & Immutability",
                "difficulty": "beginner",
                "minutes": 25,
                "tags": ["Python", "Strings"],
                "prereq_orders": [1],
                "notes": (
                    "Python strings are immutable. Methods such as `s.upper()`, `s.strip()`, and `s.replace()` return a new string "
                    "and leave the original `s` unchanged unless reassigned."
                ),
                "resources": [
                    ("String Methods Return New Strings", "notes", "Calling `s.upper()` without `s = s.upper()` discards the uppercase result."),
                    ("String Slicing Quick Reference", "notes", "Use `s[::-1]` to reverse a string and `s.strip()` to remove leading/trailing whitespace."),
                ],
            },
            {
                "order": 5,
                "title": "Lists, Aliasing & Safe Iteration",
                "difficulty": "intermediate",
                "minutes": 35,
                "tags": ["Python", "Lists", "Aliasing"],
                "prereq_orders": [2, 3],
                "notes": (
                    "Assigning `b = a` creates an alias to the same list object. Use `a.copy()` or `list(a)` for an independent shallow copy. "
                    "Avoid removing items from a list while iterating forward; build a filtered list with a comprehension instead."
                ),
                "resources": [
                    ("List Aliasing vs Copying Notes", "notes", "If `b = a`, `b.append(x)` mutates `a` as well because both names refer to the same list in memory."),
                    ("Safe List Filtering Patterns", "notes", "Prefer `[x for x in nums if x % 2 != 0]` over calling `nums.remove(x)` inside a `for` loop."),
                ],
            },
        ],
        "assessment": {
            "title": "Python Basics Diagnostic Assessment",
            "type": "initial_diagnostic",
            "time_limit": 25,
            "questions": [
                {
                    "topic_order": 1,
                    "type": "mcq",
                    "prompt": "What is the result of `5 / 2` in Python 3?",
                    "options": ["2.5", "2", "2.0", "3"],
                    "correct": "2.5",
                    "marks": 2,
                    "explanation": "The `/` operator performs true floating-point division in Python 3.",
                },
                {
                    "topic_order": 2,
                    "type": "true_false",
                    "prompt": "True or False: `range(5)` includes the integer `5`.",
                    "options": ["True", "False"],
                    "correct": "False",
                    "marks": 2,
                    "explanation": "`range(5)` yields `0, 1, 2, 3, 4` and stops before `5`.",
                },
                {
                    "topic_order": 4,
                    "type": "mcq",
                    "prompt": "What does `s = 'hi'; s.upper(); print(s)` output?",
                    "options": ["hi", "HI", "None", "Error"],
                    "correct": "hi",
                    "marks": 2,
                    "explanation": "Strings are immutable; `s.upper()` returns a new string without modifying `s`.",
                },
                {
                    "topic_order": 2,
                    "type": "coding",
                    "language": "python",
                    "prompt": "Read integer N from stdin and print the sum of integers from 1 to N inclusive.",
                    "starter_code": "n = int(input().strip())\n# Print sum 1..n\n",
                    "solution_code": "n = int(input().strip())\nprint(sum(range(1, n + 1)))\n",
                    "wrong_code": "n = int(input().strip())\nprint(sum(range(1, n)))\n",
                    "misconception_key": "off_by_one_range",
                    "test_cases": [
                        {"input": "4\n", "expected_output": "10"},
                        {"input": "5\n", "expected_output": "15"},
                    ],
                    "marks": 4,
                    "explanation": "Use `range(1, n + 1)` so `n` is included in the sum.",
                },
            ],
        },
        "exam": {
            "title": "Python Basics Comprehensive Examination",
            "duration": 30,
            "questions": [
                {
                    "topic_order": 3,
                    "type": "mcq",
                    "prompt": "What value is stored in `res` after `def f(x): print(x)` and `res = f(10)`?",
                    "options": ["None", "10", "True", "0"],
                    "correct": "None",
                    "marks": 2,
                    "explanation": "`print()` outputs to stdout; without `return`, the function returns `None`.",
                },
                {
                    "topic_order": 2,
                    "type": "true_false",
                    "prompt": "True or False: In Python, `x == 1 or 2` evaluates to `False` when `x = 5`.",
                    "options": ["True", "False"],
                    "correct": "False",
                    "marks": 2,
                    "explanation": "`(5 == 1) or 2` evaluates to `2` (truthy), not `False`.",
                },
                {
                    "topic_order": 5,
                    "type": "coding",
                    "language": "python",
                    "prompt": "Read space-separated integers into list `a`, make an independent copy `b`, append `99` only to `b`, then print `a` and `b` on separate lines.",
                    "starter_code": "a = list(map(int, input().split()))\n# Copy safely, append 99 to b, print a and b\n",
                    "solution_code": "a = list(map(int, input().split()))\nb = a.copy()\nb.append(99)\nprint(a)\nprint(b)\n",
                    "wrong_code": "a = list(map(int, input().split()))\nb = a\nb.append(99)\nprint(a)\nprint(b)\n",
                    "misconception_key": "list_aliasing",
                    "test_cases": [
                        {"input": "1 2\n", "expected_output": "[1, 2]\n[1, 2, 99]"},
                        {"input": "5\n", "expected_output": "[5]\n[5, 99]"},
                    ],
                    "marks": 4,
                    "explanation": "Use `a.copy()` so mutating `b` does not mutate `a`.",
                },
                {
                    "topic_order": 4,
                    "type": "coding",
                    "language": "python",
                    "prompt": "Read a word from stdin and print it in uppercase.",
                    "starter_code": "s = input().strip()\n# Print uppercase string\n",
                    "solution_code": "s = input().strip()\nprint(s.upper())\n",
                    "wrong_code": "s = input().strip()\ns.upper()\nprint(s)\n",
                    "misconception_key": "string_immutability",
                    "test_cases": [
                        {"input": "python\n", "expected_output": "PYTHON"},
                        {"input": "aspiro\n", "expected_output": "ASPIRO"},
                    ],
                    "marks": 4,
                    "explanation": "Assign or print the return value of `s.upper()`.",
                },
            ],
        },
    },
    {
        "code": "SEED-DS201",
        "title": "Data Structures",
        "description": "Complexity analysis, dictionaries/hash maps, stacks, queues, trees, and recursion.",
        "category": "Computer Science",
        "difficulty": "intermediate",
        "teacher_email": "teacher2@example.com",
        "topics": [
            {
                "order": 1,
                "title": "Lists, Complexity & Big-O",
                "difficulty": "beginner",
                "minutes": 30,
                "tags": ["Data Structures", "Big-O", "Lists"],
                "notes": (
                    "Python lists are dynamic arrays: index lookup `a[i]` is `O(1)`, `append()` is `O(1)` amortized, "
                    "and linear membership check `x in a` or `insert(0, x)` is `O(n)`."
                ),
                "resources": [
                    ("Python List Complexity Summary", "notes", "Use `append()` / `pop()` at the end of a list for O(1) operations; avoid `pop(0)` on large lists."),
                    ("Big-O Notation Reference", "notes", "Order growth from fastest to slowest: O(1) < O(log n) < O(n) < O(n log n) < O(n^2)."),
                ],
            },
            {
                "order": 2,
                "title": "Hash Tables: Dictionaries & Sets",
                "difficulty": "intermediate",
                "minutes": 35,
                "tags": ["Data Structures", "Dictionaries", "Sets", "Hash Map"],
                "prereq_orders": [1],
                "notes": (
                    "Dictionaries and sets use hash tables providing `O(1)` average-case lookup, insertion, and membership testing. "
                    "Keys in a dict and elements in a set must be hashable (immutable types like `int`, `str`, `tuple`)."
                ),
                "resources": [
                    ("Hash Maps & Frequency Counting", "notes", "Counting frequencies with a `dict` runs in O(n) time instead of O(n^2) nested loops."),
                    ("Sets for Uniqueness & Deduplication", "notes", "Converting a list to `set(nums)` removes duplicates in O(n) average time."),
                ],
            },
            {
                "order": 3,
                "title": "Stacks & Queues with deque",
                "difficulty": "intermediate",
                "minutes": 30,
                "tags": ["Data Structures", "Stack", "Queue", "deque"],
                "prereq_orders": [1],
                "notes": (
                    "A Stack is LIFO (Last-In, First-Out) while a Queue is FIFO (First-In, First-Out). "
                    "`collections.deque` supports `O(1)` `append`, `pop`, `appendleft`, and `popleft`."
                ),
                "resources": [
                    ("Stack vs Queue Operations", "notes", "Stacks match balanced parentheses and call stacks; queues match breadth-first traversal."),
                    ("Why collections.deque Beats list for Queues", "notes", "`list.pop(0)` shifts every remaining element in O(n), whereas `deque.popleft()` is O(1)."),
                ],
            },
            {
                "order": 4,
                "title": "Recursion & Call Stack",
                "difficulty": "intermediate",
                "minutes": 35,
                "tags": ["Data Structures", "Recursion"],
                "prereq_orders": [3],
                "notes": (
                    "Every recursive function needs a base case that terminates recursion and a recursive step moving toward that base case. "
                    "Each recursive call pushes a frame onto the call stack."
                ),
                "resources": [
                    ("Tracing Recursive Call Frames", "notes", "Always verify the base case (such as `n == 0` returning `1` for factorial) before writing recursive calls."),
                    ("Recursion vs Iteration Trade-Offs", "notes", "Deep recursion consumes O(depth) stack space and can hit Python's recursion limit."),
                ],
            },
            {
                "order": 5,
                "title": "Binary Search Trees",
                "difficulty": "advanced",
                "minutes": 40,
                "tags": ["Data Structures", "Trees", "BST"],
                "prereq_orders": [2, 4],
                "notes": (
                    "In a Binary Search Tree (BST), every node in the left subtree is smaller than the root and every node in the right "
                    "subtree is larger. In-order traversal of a BST yields values in sorted ascending order."
                ),
                "resources": [
                    ("BST Properties & Traversals", "notes", "In-order = Left, Root, Right (sorted). Pre-order = Root, Left, Right. Post-order = Left, Right, Root."),
                    ("Balanced vs Skewed Trees", "notes", "A balanced BST supports O(log n) search, while a completely skewed BST degrades to O(n)."),
                ],
            },
        ],
        "assessment": {
            "title": "Data Structures Core Assessment",
            "type": "coding_assessment",
            "time_limit": 25,
            "questions": [
                {
                    "topic_order": 2,
                    "type": "mcq",
                    "prompt": "What is the average-case lookup time complexity of a Python `dict`?",
                    "options": ["O(1)", "O(log n)", "O(n)", "O(n log n)"],
                    "correct": "O(1)",
                    "marks": 2,
                    "explanation": "Python dictionaries use hash tables for O(1) average key lookup.",
                },
                {
                    "topic_order": 3,
                    "type": "true_false",
                    "prompt": "True or False: `collections.deque.popleft()` runs in O(1) time.",
                    "options": ["True", "False"],
                    "correct": "True",
                    "marks": 2,
                    "explanation": "`deque` is implemented as a doubly-linked list of blocks, enabling O(1) pops from both ends.",
                },
                {
                    "topic_order": 5,
                    "type": "mcq",
                    "prompt": "Which traversal of a Binary Search Tree visits nodes in sorted ascending order?",
                    "options": ["In-order", "Pre-order", "Post-order", "Level-order"],
                    "correct": "In-order",
                    "marks": 2,
                    "explanation": "In-order traversal visits Left subtree, then Node, then Right subtree.",
                },
                {
                    "topic_order": 2,
                    "type": "coding",
                    "language": "python",
                    "prompt": "Read a line of space-separated integers from stdin and print the count of unique integers.",
                    "starter_code": "nums = list(map(int, input().split()))\n# Print count of unique integers\n",
                    "solution_code": "nums = list(map(int, input().split()))\nprint(len(set(nums)))\n",
                    "wrong_code": "nums = list(map(int, input().split()))\nprint(len(nums))\n",
                    "misconception_key": "unsure",
                    "test_cases": [
                        {"input": "1 2 2 3 3 3\n", "expected_output": "3"},
                        {"input": "10 20 10\n", "expected_output": "2"},
                    ],
                    "marks": 4,
                    "explanation": "Convert `nums` to a `set` to deduplicate in O(n) and print `len(set(nums))`.",
                },
            ],
        },
        "exam": {
            "title": "Data Structures Final Examination",
            "duration": 30,
            "questions": [
                {
                    "topic_order": 3,
                    "type": "mcq",
                    "prompt": "Which data structure follows FIFO (First-In, First-Out) ordering?",
                    "options": ["Queue", "Stack", "Binary Search Tree", "Heap"],
                    "correct": "Queue",
                    "marks": 2,
                    "explanation": "A Queue dequeues elements in the exact order they were enqueued (FIFO).",
                },
                {
                    "topic_order": 1,
                    "type": "true_false",
                    "prompt": "True or False: Removing elements from a list while iterating forward with `for x in nums` can skip items.",
                    "options": ["True", "False"],
                    "correct": "True",
                    "marks": 2,
                    "explanation": "Removing shifts later elements left while the loop index keeps advancing.",
                },
                {
                    "topic_order": 1,
                    "type": "coding",
                    "language": "python",
                    "prompt": "Read space-separated integers and print a Python list containing only the odd integers in original order.",
                    "starter_code": "nums = list(map(int, input().split()))\n# Print list of odd integers\n",
                    "solution_code": "nums = list(map(int, input().split()))\nprint([n for n in nums if n % 2 != 0])\n",
                    "wrong_code": "nums = list(map(int, input().split()))\nfor n in nums:\n    if n % 2 == 0:\n        nums.remove(n)\nprint(nums)\n",
                    "misconception_key": "mutate_during_iteration",
                    "test_cases": [
                        {"input": "2 4 6\n", "expected_output": "[]"},
                        {"input": "1 2 4 5\n", "expected_output": "[1, 5]"},
                    ],
                    "marks": 4,
                    "explanation": "Use a list comprehension instead of `nums.remove()` inside a forward loop.",
                },
                {
                    "topic_order": 4,
                    "type": "coding",
                    "language": "python",
                    "prompt": "Read an integer N (N >= 0) from stdin and print N factorial (N!).",
                    "starter_code": "n = int(input().strip())\n# Print n!\n",
                    "solution_code": "def fact(n):\n    return 1 if n <= 1 else n * fact(n - 1)\n\nn = int(input().strip())\nprint(fact(n))\n",
                    "wrong_code": "def fact(n):\n    print(n)\n\nn = int(input().strip())\nprint(fact(n))\n",
                    "misconception_key": "print_vs_return",
                    "test_cases": [
                        {"input": "5\n", "expected_output": "120"},
                        {"input": "0\n", "expected_output": "1"},
                    ],
                    "marks": 4,
                    "explanation": "Return `1` for `n <= 1` and return `n * fact(n - 1)` otherwise.",
                },
            ],
        },
    },
    {
        "code": "SEED-SQL301",
        "title": "SQL",
        "description": "Relational modeling, SELECT filtering, JOIN types, GROUP BY aggregations, and indexing.",
        "category": "Databases",
        "difficulty": "intermediate",
        "teacher_email": "teacher2@example.com",
        "topics": [
            {
                "order": 1,
                "title": "Relational Keys & Schema Design",
                "difficulty": "beginner",
                "minutes": 25,
                "tags": ["SQL", "Primary Key", "Foreign Key"],
                "notes": (
                    "A Primary Key uniquely identifies every row in a table and cannot be NULL. "
                    "A Foreign Key references a Primary Key in another table to enforce referential integrity."
                ),
                "resources": [
                    ("Primary vs Foreign Keys Notes", "notes", "Foreign keys prevent orphan child records pointing to nonexistent parent rows."),
                    ("Normalization Quick Summary", "notes", "Eliminate duplicate data across rows by splitting repeating groups into linked tables."),
                ],
            },
            {
                "order": 2,
                "title": "SELECT, WHERE & ORDER BY",
                "difficulty": "beginner",
                "minutes": 25,
                "tags": ["SQL", "SELECT", "WHERE"],
                "prereq_orders": [1],
                "notes": (
                    "`SELECT` chooses output columns, `WHERE` filters rows before grouping, `DISTINCT` removes duplicate rows, "
                    "and `ORDER BY ... DESC` sorts results in descending order."
                ),
                "resources": [
                    ("SQL Query Clause Order", "notes", "Logical evaluation order: FROM -> WHERE -> GROUP BY -> HAVING -> SELECT -> ORDER BY -> LIMIT."),
                    ("Filtering with NULL in SQL", "notes", "Use `IS NULL` or `IS NOT NULL` instead of `= NULL`, because `NULL = NULL` evaluates to unknown."),
                ],
            },
            {
                "order": 3,
                "title": "INNER, LEFT & RIGHT Joins",
                "difficulty": "intermediate",
                "minutes": 35,
                "tags": ["SQL", "Joins", "LEFT JOIN", "INNER JOIN"],
                "prereq_orders": [2],
                "notes": (
                    "`INNER JOIN` returns only rows with matching join keys in both tables. "
                    "`LEFT JOIN` keeps every row from the left table and fills unmatched right columns with `NULL`."
                ),
                "resources": [
                    ("INNER vs LEFT JOIN Guide", "notes", "To find left rows with no right match, use `LEFT JOIN right_tbl ON ... WHERE right_tbl.id IS NULL`."),
                    ("Self-Joins & Multi-Table Joins", "notes", "Table aliases (such as `e` and `m`) let a table join to itself cleanly."),
                ],
            },
            {
                "order": 4,
                "title": "GROUP BY, Aggregates & HAVING",
                "difficulty": "intermediate",
                "minutes": 35,
                "tags": ["SQL", "GROUP BY", "HAVING"],
                "prereq_orders": [3],
                "notes": (
                    "Aggregate functions (`COUNT`, `SUM`, `AVG`, `MIN`, `MAX`) collapse rows per `GROUP BY` bucket. "
                    "`WHERE` filters individual rows before grouping; `HAVING` filters groups after aggregation."
                ),
                "resources": [
                    ("WHERE vs HAVING Cheat Sheet", "notes", "Aggregate conditions such as `COUNT(*) > 3` are invalid in `WHERE` and must go in `HAVING`."),
                    ("COUNT(*) vs COUNT(column)", "notes", "`COUNT(*)` counts all rows including NULLs, whereas `COUNT(col)` skips rows where `col` is NULL."),
                ],
            },
            {
                "order": 5,
                "title": "B-Tree Indexing & Optimization",
                "difficulty": "advanced",
                "minutes": 35,
                "tags": ["SQL", "Indexing", "Optimization"],
                "prereq_orders": [3, 4],
                "notes": (
                    "B-Tree indexes speed up `WHERE`, `JOIN`, and `ORDER BY` lookups from O(n) full scans to O(log n). "
                    "Composite indexes follow the leftmost prefix rule and add slight overhead on `INSERT`/`UPDATE`/`DELETE`."
                ),
                "resources": [
                    ("How B-Tree Indexes Work", "notes", "Index foreign keys and high-selectivity filter columns to avoid full table scans."),
                    ("Composite Index Leftmost Prefix Rule", "notes", "An index on `(course_id, student_id)` helps filters on `course_id`, but not `student_id` alone."),
                ],
            },
        ],
        "assessment": {
            "title": "SQL Fundamentals & Joins Assessment",
            "type": "topic_test",
            "time_limit": 20,
            "questions": [
                {
                    "topic_order": 1,
                    "type": "mcq",
                    "prompt": "Which constraint uniquely identifies each row in a relational table and forbids NULL values?",
                    "options": ["PRIMARY KEY", "FOREIGN KEY", "DEFAULT", "CHECK"],
                    "correct": "PRIMARY KEY",
                    "marks": 2,
                    "explanation": "A Primary Key enforces both uniqueness and NOT NULL on a table row.",
                },
                {
                    "topic_order": 2,
                    "type": "true_false",
                    "prompt": "True or False: In SQL, `WHERE col = NULL` correctly matches rows where `col` is NULL.",
                    "options": ["True", "False"],
                    "correct": "False",
                    "marks": 2,
                    "explanation": "You must use `WHERE col IS NULL` in SQL.",
                },
                {
                    "topic_order": 3,
                    "type": "mcq",
                    "prompt": "Which JOIN keeps ALL rows from the left table even when no matching row exists in the right table?",
                    "options": ["LEFT JOIN", "INNER JOIN", "CROSS JOIN", "NATURAL INNER JOIN"],
                    "correct": "LEFT JOIN",
                    "marks": 2,
                    "explanation": "LEFT JOIN preserves every left-table row and fills unmatched right columns with NULL.",
                },
                {
                    "topic_order": 4,
                    "type": "mcq",
                    "prompt": "Which SQL clause filters groups AFTER `GROUP BY`?",
                    "options": ["HAVING", "WHERE", "ORDER BY", "DISTINCT"],
                    "correct": "HAVING",
                    "marks": 2,
                    "explanation": "HAVING evaluates aggregate conditions on grouped rows.",
                },
            ],
        },
        "exam": {
            "title": "SQL & Query Optimization Examination",
            "duration": 25,
            "questions": [
                {
                    "topic_order": 3,
                    "type": "mcq",
                    "prompt": "How can you find students who have zero rows in `results` using `students` (left) and `results` (right)?",
                    "options": [
                        "LEFT JOIN results ON students.id = results.student_id WHERE results.id IS NULL",
                        "INNER JOIN results ON students.id = results.student_id WHERE results.id IS NULL",
                        "RIGHT JOIN results ON students.id = results.student_id",
                        "SELECT DISTINCT * FROM results",
                    ],
                    "correct": "LEFT JOIN results ON students.id = results.student_id WHERE results.id IS NULL",
                    "marks": 2,
                    "explanation": "LEFT JOIN exposes unmatched rows with NULL right-side columns, which `IS NULL` isolates.",
                },
                {
                    "topic_order": 4,
                    "type": "true_false",
                    "prompt": "True or False: `COUNT(column_name)` excludes rows where `column_name` is NULL.",
                    "options": ["True", "False"],
                    "correct": "True",
                    "marks": 2,
                    "explanation": "`COUNT(col)` counts non-NULL values, unlike `COUNT(*)`.",
                },
                {
                    "topic_order": 5,
                    "type": "mcq",
                    "prompt": "Which data structure do relational databases most commonly use for standard indexes?",
                    "options": ["B-Tree", "Stack", "Queue", "Binary Heap"],
                    "correct": "B-Tree",
                    "marks": 2,
                    "explanation": "Balanced B-Tree indexes support fast O(log n) equality and range queries.",
                },
                {
                    "topic_order": 5,
                    "type": "true_false",
                    "prompt": "True or False: Adding an index speeds up SELECT queries while adding slight overhead to INSERT/UPDATE writes.",
                    "options": ["True", "False"],
                    "correct": "True",
                    "marks": 2,
                    "explanation": "Indexes accelerate reads but must be updated whenever indexed columns change.",
                },
            ],
        },
    },
]


def verify_all_coding_questions():
    """Verify every seeded coding question's reference solution passes all of its own test cases."""
    for c_spec in COURSE_SPECS:
        for group_key in ("assessment", "exam"):
            for q in c_spec[group_key]["questions"]:
                if q["type"] == "coding":
                    assert c_spec["title"] != "SQL", "SQL course must not contain coding questions"
                    res = evaluate_code_against_tests(
                        q.get("language", "python"),
                        q["solution_code"],
                        q["test_cases"],
                    )
                    if not res["all_passed"]:
                        raise RuntimeError(
                            f"Seed coding self-check failed for '{q['prompt']}': {res}"
                        )


def _is_production_env() -> bool:
    if _SHELL_PRODUCTION:
        return True
    for var in ("FLASK_ENV", "APP_ENV", "ENV"):
        if os.environ.get(var, "").strip().lower() == "production":
            return True
    return False


def _grade_and_record_result(student, target_obj, q_specs_and_models, tier, submitted_at, is_exam=False):
    """Idempotently create Result, Progress, CodeSubmission, and optional MisconceptionDiagnosis."""
    existing = Result.query.filter_by(
        student_id=student.id,
        examination_id=target_obj.id if is_exam else None,
        assessment_id=None if is_exam else target_obj.id,
    ).first()
    if existing:
        return existing, []

    answers_detail = []
    topic_totals = {}
    failed_q_ids = []
    total_score = 0.0
    max_score = 0.0
    failed_coding_records = []

    for idx, (q_spec, q_model) in enumerate(q_specs_and_models):
        max_score += float(q_model.marks)
        if tier == "strong":
            should_pass = True
        elif tier == "average":
            should_pass = (idx % 2 == 0)
        else:
            should_pass = (idx == 0 and not is_exam)

        if q_model.question_type in ("mcq", "true_false"):
            if should_pass:
                submitted = q_model.correct_answer
                is_correct = True
            else:
                wrong_opts = [o for o in (q_model.options or []) if o != q_model.correct_answer]
                submitted = wrong_opts[0] if wrong_opts else "Wrong"
                is_correct = False
            earned = float(q_model.marks) if is_correct else 0.0
            test_feedback = None
        else:
            submitted = q_spec["solution_code"] if should_pass else q_spec["wrong_code"]
            eval_res = evaluate_code_against_tests(
                q_model.language or "python", submitted, q_model.test_cases or []
            )
            test_feedback = eval_res
            ratio = eval_res["passed_count"] / max(eval_res["total_count"], 1)
            is_correct = eval_res["all_passed"]
            earned = round(float(q_model.marks) * ratio, 2)

            db.session.add(
                CodeSubmission(
                    student_id=student.id,
                    topic_id=q_model.topic_id,
                    language=q_model.language or "python",
                    source_code=submitted,
                    stdout_output="\n".join(r["actual_output"] for r in eval_res["results"]),
                    stderr_output="",
                    exit_code=0 if is_correct else 1,
                    passed=is_correct,
                    execution_ms=25,
                    created_at=submitted_at,
                )
            )
            if not is_correct:
                failed_coding_records.append((q_model, q_spec, submitted))

        total_score += earned
        if not is_correct:
            failed_q_ids.append(q_model.id)

        if q_model.topic_id:
            t_entry = topic_totals.setdefault(
                str(q_model.topic_id),
                {
                    "topic_id": q_model.topic_id,
                    "topic_title": q_model.topic.title if q_model.topic else "",
                    "earned": 0.0,
                    "possible": 0.0,
                    "failed_count": 0,
                },
            )
            t_entry["earned"] += earned
            t_entry["possible"] += float(q_model.marks)
            if not is_correct:
                t_entry["failed_count"] += 1

        answers_detail.append(
            {
                "question_id": q_model.id,
                "topic_id": q_model.topic_id,
                "question_type": q_model.question_type,
                "prompt": q_model.prompt,
                "submitted_answer": submitted,
                "correct_answer": q_model.correct_answer if q_model.question_type != "coding" else "Passed all test cases",
                "is_correct": is_correct,
                "earned_marks": earned,
                "max_marks": q_model.marks,
                "explanation": q_model.explanation or "",
                "test_feedback": test_feedback,
            }
        )

    pct = round((total_score / max_score) * 100, 1) if max_score > 0 else 0.0
    pass_mark = target_obj.passing_percentage if is_exam else target_obj.passing_score
    passed = pct >= float(pass_mark)

    weak_topic_ids = []
    for stats in topic_totals.values():
        t_pct = round((stats["earned"] / stats["possible"]) * 100, 1) if stats["possible"] else 0.0
        stats["percentage"] = t_pct
        if t_pct < 65.0:
            weak_topic_ids.append(stats["topic_id"])

        topic_obj = db.session.get(Topic, stats["topic_id"])
        if topic_obj:
            prog = Progress.query.filter_by(student_id=student.id, topic_id=topic_obj.id).first()
            if not prog:
                prog = Progress(
                    student_id=student.id,
                    course_id=topic_obj.course_id,
                    topic_id=topic_obj.id,
                    status="completed" if t_pct >= 75.0 else "in_progress",
                    mastery_score=t_pct,
                    time_spent_minutes=30 if t_pct >= 75.0 else 15,
                    completed_at=submitted_at if t_pct >= 75.0 else None,
                    last_accessed_at=submitted_at,
                )
                db.session.add(prog)

    result = Result(
        student_id=student.id,
        assessment_id=None if is_exam else target_obj.id,
        examination_id=target_obj.id if is_exam else None,
        score=total_score,
        max_score=max_score,
        percentage=pct,
        passed=passed,
        answers_detail=answers_detail,
        topic_breakdown=topic_totals,
        weak_topic_ids=weak_topic_ids,
        failed_question_ids=failed_q_ids,
        time_taken_seconds=420 if is_exam else 240,
        submitted_at=submitted_at,
    )
    db.session.add(result)
    db.session.flush()
    return result, failed_coding_records


def run_seed(reset_passwords: bool = False, force: bool = False):
    if _is_production_env() and not force:
        print("Refusing to run seed script in production environment without --force.", file=sys.stderr)
        sys.exit(1)

    verify_all_coding_questions()

    app = create_app()
    demo_password = secrets.token_urlsafe(12)
    created_accounts = 0
    reset_count = 0

    with app.app_context():
        db.create_all()

        # 1. Seed 2 Approved Teachers (never create an admin)
        teachers = {}
        for spec in TEACHER_SPECS:
            user = User.query.filter_by(email=spec["email"]).first()
            if not user:
                kwargs = {
                    "email": spec["email"],
                    "full_name": spec["full_name"],
                    "role": "teacher",
                    "is_active": True,
                }
                if hasattr(User, "approval_status"):
                    kwargs["approval_status"] = "approved"
                user = User(**kwargs)
                user.set_password(demo_password)
                db.session.add(user)
                db.session.flush()
                db.session.add(
                    TeacherProfile(
                        user_id=user.id,
                        department=spec["department"],
                        specialization=spec["specialization"],
                    )
                )
                created_accounts += 1
            elif reset_passwords:
                user.set_password(demo_password)
                reset_count += 1
            teachers[spec["email"]] = user

        # 2. Seed 15 Students
        students = []
        for email, full_name, tier, skill_level, pref, interests in STUDENT_TIERS:
            user = User.query.filter_by(email=email).first()
            if not user:
                kwargs = {
                    "email": email,
                    "full_name": full_name,
                    "role": "student",
                    "is_active": True,
                }
                if hasattr(User, "approval_status"):
                    kwargs["approval_status"] = "approved"
                user = User(**kwargs)
                user.set_password(demo_password)
                db.session.add(user)
                db.session.flush()
                db.session.add(
                    StudentProfile(
                        user_id=user.id,
                        academic_level="Undergraduate",
                        major="Computer Science",
                        skill_level=skill_level,
                        learning_preference=pref,
                        daily_study_minutes=45,
                        interests=interests,
                        skills={},
                        learning_goal=f"Build mastery in {', '.join(interests[:2])}",
                        onboarding_completed=True,
                    )
                )
                created_accounts += 1
            elif reset_passwords:
                user.set_password(demo_password)
                reset_count += 1
            students.append((user, tier))

        db.session.flush()

        # 3. Seed 3 Courses, 5 Topics each, 2 Resources per Topic, 1 Assessment + 1 Exam + 8 Questions per Course
        course_evals = []
        for c_spec in COURSE_SPECS:
            course = Course.query.filter_by(code=c_spec["code"]).first()
            if not course:
                course = Course(
                    code=c_spec["code"],
                    title=c_spec["title"],
                    description=c_spec["description"],
                    category=c_spec["category"],
                    difficulty=c_spec["difficulty"],
                    teacher_id=teachers[c_spec["teacher_email"]].id,
                    is_published=True,
                )
                db.session.add(course)
                db.session.flush()

            topics_by_order = {}
            note_history = _load_note_history()
            for t_spec in c_spec["topics"]:
                topic = Topic.query.filter_by(course_id=course.id, title=t_spec["title"]).first()
                resolved_note, _ = _resolve_topic_note(c_spec["code"], t_spec)
                if not topic:
                    prereq_ids = [
                        topics_by_order[po].id
                        for po in t_spec.get("prereq_orders", [])
                        if po in topics_by_order
                    ]
                    topic = Topic(
                        course_id=course.id,
                        title=t_spec["title"],
                        description=f"Core concepts and practice for {t_spec['title']}.",
                        content_markdown=resolved_note,
                        order_index=t_spec["order"],
                        difficulty=t_spec["difficulty"],
                        estimated_minutes=t_spec["minutes"],
                        tags=t_spec["tags"],
                        prerequisite_topic_ids=prereq_ids,
                    )
                    db.session.add(topic)
                    db.session.flush()
                    key = f"{c_spec['code']}::{t_spec['title']}"
                    hashes = set(note_history.get(key, []))
                    hashes.add(_note_hash(t_spec["notes"]))
                    hashes.add(_note_hash(resolved_note))
                    note_history[key] = sorted(hashes)
                topics_by_order[t_spec["order"]] = topic

                for r_title, r_type, r_text in t_spec["resources"]:
                    res = Resource.query.filter_by(topic_id=topic.id, title=r_title).first()
                    if not res:
                        db.session.add(
                            Resource(
                                topic_id=topic.id,
                                title=r_title,
                                resource_type=r_type,
                                url="",
                                content_text=r_text,
                                difficulty=t_spec["difficulty"],
                                duration_minutes=15,
                                created_by=course.teacher_id,
                            )
                        )

            _save_note_history(note_history)
            db.session.flush()

            # Assessment (4 questions)
            a_spec = c_spec["assessment"]
            assessment = Assessment.query.filter_by(course_id=course.id, title=a_spec["title"]).first()
            if not assessment:
                assessment = Assessment(
                    title=a_spec["title"],
                    description=f"Evaluate understanding of {c_spec['title']}.",
                    assessment_type=a_spec["type"],
                    course_id=course.id,
                    time_limit_minutes=a_spec["time_limit"],
                    passing_score=60.0,
                    is_published=True,
                    created_by=course.teacher_id,
                )
                db.session.add(assessment)
                db.session.flush()

            a_q_pairs = []
            for q_spec in a_spec["questions"]:
                q = Question.query.filter_by(assessment_id=assessment.id, prompt=q_spec["prompt"]).first()
                if not q:
                    q = Question(
                        assessment_id=assessment.id,
                        topic_id=topics_by_order[q_spec["topic_order"]].id,
                        question_type=q_spec["type"],
                        prompt=q_spec["prompt"],
                        options=q_spec.get("options", []),
                        correct_answer=q_spec.get("correct", ""),
                        starter_code=q_spec.get("starter_code", ""),
                        language=q_spec.get("language", "python"),
                        test_cases=q_spec.get("test_cases", []),
                        marks=float(q_spec["marks"]),
                        difficulty=topics_by_order[q_spec["topic_order"]].difficulty,
                        explanation=q_spec["explanation"],
                    )
                    db.session.add(q)
                    db.session.flush()
                a_q_pairs.append((q_spec, q))

            # Examination (4 questions)
            e_spec = c_spec["exam"]
            exam = Examination.query.filter_by(course_id=course.id, title=e_spec["title"]).first()
            if not exam:
                exam = Examination(
                    title=e_spec["title"],
                    description=f"Timed final examination for {c_spec['title']}.",
                    course_id=course.id,
                    duration_minutes=e_spec["duration"],
                    passing_percentage=60.0,
                    is_published=True,
                    created_by=course.teacher_id,
                )
                db.session.add(exam)
                db.session.flush()

            e_q_pairs = []
            for q_spec in e_spec["questions"]:
                q = Question.query.filter_by(examination_id=exam.id, prompt=q_spec["prompt"]).first()
                if not q:
                    q = Question(
                        examination_id=exam.id,
                        topic_id=topics_by_order[q_spec["topic_order"]].id,
                        question_type=q_spec["type"],
                        prompt=q_spec["prompt"],
                        options=q_spec.get("options", []),
                        correct_answer=q_spec.get("correct", ""),
                        starter_code=q_spec.get("starter_code", ""),
                        language=q_spec.get("language", "python"),
                        test_cases=q_spec.get("test_cases", []),
                        marks=float(q_spec["marks"]),
                        difficulty=topics_by_order[q_spec["topic_order"]].difficulty,
                        explanation=q_spec["explanation"],
                    )
                    db.session.add(q)
                    db.session.flush()
                e_q_pairs.append((q_spec, q))

            course_evals.append((course, topics_by_order, assessment, a_q_pairs, exam, e_q_pairs))

        db.session.commit()

        # 4. Seed varied student results, progress, and misconception evidence over last 30 days
        now = datetime.now(timezone.utc)
        for s_idx, (student, tier) in enumerate(students):
            for c_idx, (course, topics_by_order, assessment, a_q_pairs, exam, e_q_pairs) in enumerate(course_evals):
                days_ago_assess = (s_idx * 2 + c_idx * 3) % 28 + 2
                days_ago_exam = max(1, days_ago_assess - 1)
                t_assess = now - timedelta(days=days_ago_assess)
                t_exam = now - timedelta(days=days_ago_exam)

                a_res, a_failed_coding = _grade_and_record_result(
                    student, assessment, a_q_pairs, tier, t_assess, is_exam=False
                )
                e_res, e_failed_coding = _grade_and_record_result(
                    student, exam, e_q_pairs, tier, t_exam, is_exam=True
                )

                # Seed additional topic progress so strong/average/struggling students have distinct completion
                for order_num, topic in topics_by_order.items():
                    prog = Progress.query.filter_by(student_id=student.id, topic_id=topic.id).first()
                    if not prog:
                        if tier == "strong" or (tier == "average" and order_num <= 3):
                            status = "completed"
                            mastery = 92.0 if tier == "strong" else 76.0
                            comp_at = now - timedelta(days=(s_idx + order_num) % 25 + 1)
                        elif tier == "average" or (tier == "struggling" and order_num <= 2):
                            status = "in_progress"
                            mastery = 55.0 if tier == "average" else 35.0
                            comp_at = None
                        else:
                            continue
                        db.session.add(
                            Progress(
                                student_id=student.id,
                                course_id=course.id,
                                topic_id=topic.id,
                                status=status,
                                mastery_score=mastery,
                                time_spent_minutes=35 if status == "completed" else 15,
                                completed_at=comp_at,
                                last_accessed_at=now - timedelta(days=(s_idx + order_num) % 25 + 1),
                            )
                        )

                # Misconception evidence (only if MisconceptionDiagnosis model exists)
                if HAS_MISCONCEPTIONS:
                    for q_model, q_spec, wrong_code in a_failed_coding + e_failed_coding:
                        existing_diag = MisconceptionDiagnosis.query.filter_by(
                            student_id=student.id,
                            question_id=q_model.id,
                        ).first()
                        if existing_diag:
                            continue

                        m_key = q_spec.get("misconception_key", "unsure")
                        entry = MISCONCEPTION_BY_KEY.get(m_key) or UNSURE_FALLBACK
                        true_out = execute_code("python", entry["probe_snippet"]).get("stdout", "").strip()

                        if tier == "struggling" and s_idx % 2 == 0:
                            status = "confirmed"
                            pred = entry["misconception_output"]
                            matched = True
                            conf_at = t_exam
                            fixed_at = None
                            ev = [
                                {"event": "diagnosed", "at": t_assess.isoformat(), "source": "seed"},
                                {
                                    "event": "prediction_submitted",
                                    "at": t_exam.isoformat(),
                                    "student_prediction": pred,
                                    "true_output": true_out,
                                    "matched_misconception": True,
                                },
                            ]
                        elif tier == "average":
                            status = "fixed"
                            pred = entry["misconception_output"]
                            matched = True
                            conf_at = t_assess
                            fixed_at = t_exam
                            ev = [
                                {"event": "diagnosed", "at": t_assess.isoformat(), "source": "seed"},
                                {"event": "prediction_submitted", "at": t_assess.isoformat(), "matched_misconception": True},
                                {"event": "retry_submitted", "at": t_exam.isoformat(), "all_passed": True},
                            ]
                        else:
                            status = "suspected" if m_key in MISCONCEPTION_BY_KEY else "unsure"
                            pred = ""
                            matched = False
                            conf_at = None
                            fixed_at = None
                            ev = [{"event": "diagnosed", "at": t_assess.isoformat(), "source": "seed"}]

                        db.session.add(
                            MisconceptionDiagnosis(
                                student_id=student.id,
                                question_id=q_model.id,
                                result_id=a_res.id,
                                topic_id=q_model.topic_id,
                                misconception_key=entry["key"],
                                misconception_title=entry["title"],
                                misconception_description=entry["description"],
                                status=status,
                                diagnosis_source="seed",
                                submitted_code=wrong_code,
                                probe_snippet=entry["probe_snippet"],
                                misconception_output=entry["misconception_output"],
                                expected_output=true_out,
                                student_prediction=pred,
                                prediction_matched=matched,
                                explanation=f"{entry['title']}: {entry['description']}" if pred else "",
                                retry_prompt=entry["retry_problem"]["prompt"],
                                retry_starter_code=entry["retry_problem"]["starter_code"],
                                retry_test_cases=entry["retry_problem"]["test_cases"],
                                retry_submitted_code=q_spec["solution_code"] if status == "fixed" else "",
                                evidence=ev,
                                created_at=t_assess,
                                updated_at=fixed_at or conf_at or t_assess,
                                confirmed_at=conf_at,
                                fixed_at=fixed_at,
                            )
                        )

            db.session.commit()
            generate_study_path(student.id)

        chunks_count = rag_index.rebuild()

        # Print summary counts and demo emails (password printed only once if new/reset)
        print("\n=== Aspiro Seed Summary ===")
        print(f"Teachers:    {User.query.filter_by(role='teacher').count()}")
        print(f"Students:    {User.query.filter_by(role='student').count()}")
        print(f"Admins:      {User.query.filter_by(role='admin').count()}")
        print(f"Courses:     {Course.query.count()}")
        print(f"Topics:      {Topic.query.count()}")
        print(f"Resources:   {Resource.query.count()}")
        print(f"Assessments: {Assessment.query.count()}")
        print(f"Exams:       {Examination.query.count()}")
        print(f"Questions:   {Question.query.count()}")
        print(f"Results:     {Result.query.count()}")
        print(f"Progress:    {Progress.query.count()}")
        if HAS_MISCONCEPTIONS:
            print(f"Diagnoses:   {MisconceptionDiagnosis.query.count()}")
        print(f"RAG Chunks:  {chunks_count}")

        print("\nDemo Teacher Emails:")
        for spec in TEACHER_SPECS:
            print(f"  - {spec['email']}")

        print("\nDemo Student Emails:")
        for email, _, tier, *_ in STUDENT_TIERS:
            print(f"  - {email} ({tier})")

        if created_accounts > 0 or reset_count > 0:
            print(f"\nDemo password (shown once, not saved to disk): {demo_password}")
        else:
            print("\nNo new accounts created and --reset-passwords not set; existing passwords unchanged.")


def update_seeded_notes(
    force: bool = False,
    content_dir: Path | None = None,
    manifest_path: Path | None = None,
    app=None,
) -> dict:
    """Update notes only for seeded topics, skipping any note edited by a teacher."""
    if _is_production_env() and not force:
        print("Refusing to run seed script in production environment without --force.", file=sys.stderr)
        sys.exit(1)

    app = app or create_app()
    updated = []
    unchanged = []
    skipped_edited = []
    missing = []

    with app.app_context():
        history = _load_note_history(manifest_path)

        for c_spec in COURSE_SPECS:
            course = Course.query.filter_by(code=c_spec["code"]).first()
            if not course:
                for t_spec in c_spec["topics"]:
                    missing.append(f"{c_spec['title']} / {t_spec['title']} (course not seeded)")
                continue

            for t_spec in c_spec["topics"]:
                topic = Topic.query.filter_by(course_id=course.id, title=t_spec["title"]).first()
                label = f"{c_spec['title']} / {t_spec['title']}"
                if not topic:
                    missing.append(label)
                    continue

                target_note, has_md = _resolve_topic_note(c_spec["code"], t_spec, content_dir=content_dir)
                if not has_md:
                    unchanged.append(f"{label} (no markdown file yet)")
                    continue

                hist_key = f"{c_spec['code']}::{t_spec['title']}"
                known_hashes = set(history.get(hist_key, []))
                known_hashes.add(_note_hash(t_spec["notes"]))

                current_raw = topic.content_markdown
                target_hash = _note_hash(target_note)
                current_hash = _note_hash(current_raw or "")

                if current_raw is not None and current_hash == target_hash:
                    known_hashes.add(target_hash)
                    history[hist_key] = sorted(known_hashes)
                    unchanged.append(label)
                    continue

                if current_raw is None or current_hash in known_hashes:
                    topic.content_markdown = target_note
                    known_hashes.add(target_hash)
                    history[hist_key] = sorted(known_hashes)
                    updated.append(label)
                else:
                    skipped_edited.append(label)

        db.session.commit()
        _save_note_history(history, manifest_path=manifest_path)
        chunks_count = rag_index.rebuild()

    print("\n=== Seeded Notes Update Summary ===")
    print(f"Updated ({len(updated)}):")
    for item in updated:
        print(f"  - {item}")
    print(f"Already up to date ({len(unchanged)}):")
    for item in unchanged:
        print(f"  - {item}")
    print(f"Skipped (teacher edited) ({len(skipped_edited)}):")
    for item in skipped_edited:
        print(f"  - {item}")
    if missing:
        print(f"Missing seeded topics ({len(missing)}):")
        for item in missing:
            print(f"  - {item}")
    print(f"RAG Chunks rebuilt: {chunks_count}")

    return {
        "updated": updated,
        "unchanged": unchanged,
        "skipped_edited": skipped_edited,
        "missing": missing,
        "rag_chunks": chunks_count,
    }


def main():
    parser = argparse.ArgumentParser(description="Seed realistic sample data for Aspiro.")
    parser.add_argument(
        "--reset-passwords",
        action="store_true",
        help="Assign a new random password to demo accounts created by this script.",
    )
    parser.add_argument(
        "--update-notes",
        action="store_true",
        help="Update detailed lesson notes for seeded topics without overwriting teacher-edited notes.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Allow running in production environment.",
    )
    args = parser.parse_args()
    if args.update_notes:
        update_seeded_notes(force=args.force)
    else:
        run_seed(reset_passwords=args.reset_passwords, force=args.force)


if __name__ == "__main__":
    main()
