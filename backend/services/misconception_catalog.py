"""Catalog of 10 common Python programming misconceptions with predict-the-output probes and retry exercises."""

PYTHON_MISCONCEPTIONS = [
    {
        "key": "off_by_one_range",
        "title": "Off-by-One with range()",
        "description": "Assuming range(n) includes n instead of stopping at n - 1.",
        "probe_snippet": "total = 0\nfor i in range(4):\n    total += i\nprint(total)",
        "misconception_output": "10",
        "rag_query": "Python range() function upper bound off-by-one loop control flow",
        "retry_problem": {
            "prompt": "Read integer N from stdin and print the sum of integers from 1 to N inclusive.",
            "starter_code": "n = int(input().strip())\n# Print sum from 1 to n inclusive\n",
            "test_cases": [
                {"input": "4\n", "expected_output": "10"},
                {"input": "5\n", "expected_output": "15"},
            ],
        },
    },
    {
        "key": "mutable_default_arg",
        "title": "Mutable Default Argument",
        "description": "Expecting a default list parameter (lst=[]) to reset on every function call instead of persisting.",
        "probe_snippet": "def add(x, lst=[]):\n    lst.append(x)\n    return lst\nadd(1)\nprint(add(2))",
        "misconception_output": "[2]",
        "rag_query": "Python mutable default argument function parameters None pattern",
        "retry_problem": {
            "prompt": "Read two space-separated integers a and b. Write a function using a safe default (None) that appends a single value to a fresh list and prints [a] and [b] on separate lines.",
            "starter_code": "def make_item(val, items=None):\n    # Return a new list containing val when items is None\n    pass\n\na, b = map(int, input().split())\nprint(make_item(a))\nprint(make_item(b))\n",
            "test_cases": [
                {"input": "1 2\n", "expected_output": "[1]\n[2]"},
                {"input": "7 9\n", "expected_output": "[7]\n[9]"},
            ],
        },
    },
    {
        "key": "list_aliasing",
        "title": "List Aliasing vs Copying",
        "description": "Believing b = a creates an independent copy of a list rather than an alias to the same list.",
        "probe_snippet": "a = [1, 2]\nb = a\nb.append(3)\nprint(a)",
        "misconception_output": "[1, 2]",
        "rag_query": "Python list reference aliasing vs copy() shallow copy",
        "retry_problem": {
            "prompt": "Read space-separated integers into list a. Copy a safely into b, append 99 only to b, and print a followed by b on two lines.",
            "starter_code": "a = list(map(int, input().split()))\n# Create an independent copy b, append 99 to b, then print a and b\n",
            "test_cases": [
                {"input": "1 2\n", "expected_output": "[1, 2]\n[1, 2, 99]"},
                {"input": "5\n", "expected_output": "[5]\n[5, 99]"},
            ],
        },
    },
    {
        "key": "mutate_during_iteration",
        "title": "Mutating a List While Iterating",
        "description": "Removing items from a list while iterating forward over it skips elements due to index shifting.",
        "probe_snippet": "nums = [2, 4, 6]\nfor n in nums:\n    if n % 2 == 0:\n        nums.remove(n)\nprint(nums)",
        "misconception_output": "[]",
        "rag_query": "Python modifying list while iterating list comprehension filtering",
        "retry_problem": {
            "prompt": "Read space-separated integers and print a list containing only the odd integers (preserving order).",
            "starter_code": "nums = list(map(int, input().split()))\n# Filter out all even numbers safely without skipping\n",
            "test_cases": [
                {"input": "2 4 6\n", "expected_output": "[]"},
                {"input": "1 2 4 5\n", "expected_output": "[1, 5]"},
            ],
        },
    },
    {
        "key": "integer_vs_float_division",
        "title": "True Division (/) vs Floor Division (//)",
        "description": "Confusing / (always returns float in Python 3) with // (floor division).",
        "probe_snippet": "print(5 / 2, 5 // 2)",
        "misconception_output": "2 2",
        "rag_query": "Python division operator / vs floor division //",
        "retry_problem": {
            "prompt": "Read two integers a and b. Print the floor quotient a // b and exact quotient a / b separated by a space.",
            "starter_code": "a, b = map(int, input().split())\n# Print floor quotient then float quotient\n",
            "test_cases": [
                {"input": "7 2\n", "expected_output": "3 3.5"},
                {"input": "9 4\n", "expected_output": "2 2.25"},
            ],
        },
    },
    {
        "key": "string_immutability",
        "title": "String Immutability",
        "description": "Assuming string methods like s.upper() mutate the string in-place instead of returning a new string.",
        "probe_snippet": "s = 'hello'\ns.upper()\nprint(s)",
        "misconception_output": "HELLO",
        "rag_query": "Python string immutability upper() replace() return value",
        "retry_problem": {
            "prompt": "Read a string from stdin, convert it to uppercase properly, and print it.",
            "starter_code": "s = input().strip()\n# Reassign or print the returned uppercase string\n",
            "test_cases": [
                {"input": "aspiro\n", "expected_output": "ASPIRO"},
                {"input": "python\n", "expected_output": "PYTHON"},
            ],
        },
    },
    {
        "key": "or_operator_precedence",
        "title": "Chained 'or' Comparison Mistake",
        "description": "Writing (x == 1 or 2) thinking it tests (x == 1 or x == 2), when non-zero 2 is always truthy.",
        "probe_snippet": "x = 5\nif x == 1 or 2:\n    print('yes')\nelse:\n    print('no')",
        "misconception_output": "no",
        "rag_query": "Python boolean or operator precedence comparison x == 1 or x == 2",
        "retry_problem": {
            "prompt": "Read an integer x from stdin. Print 'yes' if x is 1 or 2, otherwise print 'no'.",
            "starter_code": "x = int(input().strip())\n# Check properly if x equals 1 or 2\n",
            "test_cases": [
                {"input": "5\n", "expected_output": "no"},
                {"input": "2\n", "expected_output": "yes"},
            ],
        },
    },
    {
        "key": "scope_unbound_local",
        "title": "Function Variable Scope Shadowing",
        "description": "Expecting an assignment inside a function (x = 20) to modify a global variable without global/return.",
        "probe_snippet": "x = 10\ndef f():\n    x = 20\nf()\nprint(x)",
        "misconception_output": "20",
        "rag_query": "Python LEGB variable scope local vs global return value",
        "retry_problem": {
            "prompt": "Read integer x from stdin. Define a function double_val(val) that returns val * 2, assign its return value back to x, and print x.",
            "starter_code": "x = int(input().strip())\ndef double_val(val):\n    return val * 2\n# Update x using double_val and print x\n",
            "test_cases": [
                {"input": "10\n", "expected_output": "20"},
                {"input": "7\n", "expected_output": "14"},
            ],
        },
    },
    {
        "key": "print_vs_return",
        "title": "print() vs return in Functions",
        "description": "Thinking print() inside a function sends a value back to the caller instead of returning None.",
        "probe_snippet": "def double(n):\n    print(n * 2)\nres = double(3)\nprint(res)",
        "misconception_output": "6\n6",
        "rag_query": "Python difference between print and return None in functions",
        "retry_problem": {
            "prompt": "Read integer n from stdin. Define square(n) using return (not print inside square) and print square(n) + 1.",
            "starter_code": "def square(n):\n    # Return n * n\n    pass\n\nn = int(input().strip())\nprint(square(n) + 1)\n",
            "test_cases": [
                {"input": "3\n", "expected_output": "10"},
                {"input": "5\n", "expected_output": "26"},
            ],
        },
    },
    {
        "key": "late_binding_closure",
        "title": "Late-Binding Loop Closures",
        "description": "Assuming lambdas created inside a loop capture the current loop value instead of referencing the final value.",
        "probe_snippet": "funcs = [lambda: i for i in range(3)]\nprint([fn() for fn in funcs])",
        "misconception_output": "[0, 1, 2]",
        "rag_query": "Python late binding closure lambda loop default argument",
        "retry_problem": {
            "prompt": "Read integer n from stdin. Build n functions f_0..f_{n-1} using default arg binding (lambda i=i: i) and print [fn() for fn in funcs].",
            "starter_code": "n = int(input().strip())\n# Fix late binding so calling each function returns 0, 1, ..., n-1\nfuncs = []\nprint([fn() for fn in funcs])\n",
            "test_cases": [
                {"input": "3\n", "expected_output": "[0, 1, 2]"},
                {"input": "4\n", "expected_output": "[0, 1, 2, 3]"},
            ],
        },
    },
]

MISCONCEPTION_BY_KEY = {item["key"]: item for item in PYTHON_MISCONCEPTIONS}

UNSURE_FALLBACK = {
    "key": "unsure",
    "title": "General Python Execution Check",
    "description": "Could not pinpoint a single specific misconception automatically; verify execution flow with a short trace.",
    "probe_snippet": "nums = [10, 20, 30]\nprint(nums[-1], len(nums))",
    "misconception_output": "10 3",
    "rag_query": "Python indexing negative index len() basics",
    "retry_problem": {
        "prompt": "Read space-separated integers and print the last integer followed by the total count, separated by a space.",
        "starter_code": "nums = list(map(int, input().split()))\n# Print last element and length\n",
        "test_cases": [
            {"input": "10 20 30\n", "expected_output": "30 3"},
            {"input": "4 8\n", "expected_output": "8 2"},
        ],
    },
}
