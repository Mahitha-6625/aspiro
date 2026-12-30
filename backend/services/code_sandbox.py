import os
import shutil
import subprocess
import sys
import tempfile
import time
from flask import current_app


def _get_timeout() -> int:
    try:
        return int(current_app.config.get("SANDBOX_TIMEOUT_SECONDS", 5))
    except RuntimeError:
        return 5


def execute_code(language: str, source_code: str, stdin_data: str = "") -> dict:
    """Execute Python or JavaScript code inside an isolated temporary directory."""
    lang = (language or "python").strip().lower()
    timeout = _get_timeout()

    if not source_code or not source_code.strip():
        return {
            "stdout": "",
            "stderr": "No source code provided.",
            "exit_code": 1,
            "passed": False,
            "execution_ms": 0,
        }

    with tempfile.TemporaryDirectory(prefix="aspiro_sandbox_") as tmpdir:
        start = time.perf_counter()
        try:
            if lang == "python":
                file_path = os.path.join(tmpdir, "main.py")
                with open(file_path, "w", encoding="utf-8") as f:
                    f.write(source_code)
                cmd = [sys.executable, "-I", file_path]
            elif lang in ("javascript", "js", "node"):
                node_bin = shutil.which("node")
                if not node_bin:
                    return {
                        "stdout": "",
                        "stderr": "Node.js runtime is not available on this server.",
                        "exit_code": 1,
                        "passed": False,
                        "execution_ms": 0,
                    }
                file_path = os.path.join(tmpdir, "main.js")
                with open(file_path, "w", encoding="utf-8") as f:
                    f.write(source_code)
                cmd = [node_bin, file_path]
            else:
                return {
                    "stdout": "",
                    "stderr": f"Unsupported language '{language}'. Supported: python, javascript.",
                    "exit_code": 1,
                    "passed": False,
                    "execution_ms": 0,
                }

            proc = subprocess.run(
                cmd,
                input=stdin_data or "",
                capture_output=True,
                text=True,
                cwd=tmpdir,
                timeout=timeout,
                env={"PATH": os.environ.get("PATH", "/usr/bin:/bin:/usr/local/bin")},
            )
            elapsed_ms = int((time.perf_counter() - start) * 1000)
            stdout = proc.stdout[:10000]
            stderr = proc.stderr[:10000]
            return {
                "stdout": stdout,
                "stderr": stderr,
                "exit_code": proc.returncode,
                "passed": proc.returncode == 0,
                "execution_ms": elapsed_ms,
            }
        except subprocess.TimeoutExpired:
            elapsed_ms = int((time.perf_counter() - start) * 1000)
            return {
                "stdout": "",
                "stderr": f"Execution timed out after {timeout} seconds.",
                "exit_code": 124,
                "passed": False,
                "execution_ms": elapsed_ms,
            }
        except Exception as exc:
            elapsed_ms = int((time.perf_counter() - start) * 1000)
            return {
                "stdout": "",
                "stderr": f"Sandbox execution error: {exc}",
                "exit_code": 1,
                "passed": False,
                "execution_ms": elapsed_ms,
            }


def evaluate_code_against_tests(language: str, source_code: str, test_cases: list) -> dict:
    """Run code against a list of {'input': ..., 'expected_output': ...} test cases."""
    if not test_cases:
        res = execute_code(language, source_code)
        return {
            "all_passed": res["passed"],
            "passed_count": 1 if res["passed"] else 0,
            "total_count": 1,
            "results": [
                {
                    "test_case": 1,
                    "passed": res["passed"],
                    "actual_output": res["stdout"].strip(),
                    "expected_output": "",
                    "stderr": res["stderr"],
                }
            ],
        }

    results = []
    passed_count = 0
    for idx, case in enumerate(test_cases, start=1):
        test_input = str(case.get("input", ""))
        expected = str(case.get("expected_output", "")).strip()
        exec_res = execute_code(language, source_code, stdin_data=test_input)
        actual = exec_res["stdout"].strip()
        ok = exec_res["exit_code"] == 0 and actual == expected
        if ok:
            passed_count += 1
        results.append(
            {
                "test_case": idx,
                "input": test_input,
                "expected_output": expected,
                "actual_output": actual,
                "stderr": exec_res["stderr"],
                "passed": ok,
                "execution_ms": exec_res["execution_ms"],
            }
        )

    return {
        "all_passed": passed_count == len(test_cases),
        "passed_count": passed_count,
        "total_count": len(test_cases),
        "results": results,
    }

