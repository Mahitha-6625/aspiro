from flask import Blueprint, request
from extensions import db
from models.evaluation import Question
from models.learning import CodeSubmission
from models.user import User
from services.code_sandbox import execute_code, evaluate_code_against_tests
from utils.decorators import role_required
from utils.responses import api_success, api_error

playground_bp = Blueprint("playground", __name__)


@playground_bp.route("/run", methods=["POST"])
@role_required("student", "teacher", "admin")
def run_code(current_user: User):
    data = request.get_json(silent=True) or {}
    language = data.get("language", "python")
    source_code = data.get("source_code", "")
    stdin_data = data.get("stdin", "")
    topic_id = data.get("topic_id")
    question_id = data.get("question_id")

    if not source_code.strip():
        return api_error("Please enter code to execute.", 400)

    test_report = None
    if question_id:
        question = Question.query.get(int(question_id))
        if question and question.question_type == "coding":
            test_report = evaluate_code_against_tests(
                language, source_code, question.test_cases or []
            )
            exec_result = {
                "stdout": "\n".join(
                    f"Case {r['test_case']}: {'PASS' if r['passed'] else 'FAIL'} (got: {r['actual_output']!r})"
                    for r in test_report["results"]
                ),
                "stderr": next((r["stderr"] for r in test_report["results"] if r["stderr"]), ""),
                "exit_code": 0 if test_report["all_passed"] else 1,
                "passed": test_report["all_passed"],
                "execution_ms": sum(r.get("execution_ms", 0) for r in test_report["results"]),
            }
        else:
            exec_result = execute_code(language, source_code, stdin_data)
    else:
        exec_result = execute_code(language, source_code, stdin_data)

    submission = CodeSubmission(
        student_id=current_user.id,
        topic_id=int(topic_id) if topic_id else None,
        language=language,
        source_code=source_code,
        stdin_data=stdin_data,
        stdout_output=exec_result["stdout"],
        stderr_output=exec_result["stderr"],
        exit_code=exec_result["exit_code"],
        passed=exec_result["passed"],
        execution_ms=exec_result["execution_ms"],
    )
    db.session.add(submission)
    db.session.commit()

    return api_success(
        {
            "execution": exec_result,
            "test_report": test_report,
            "submission": submission.to_dict(),
        }
    )


@playground_bp.route("/history", methods=["GET"])
@role_required("student", "teacher", "admin")
def get_history(current_user: User):
    runs = (
        CodeSubmission.query.filter_by(student_id=current_user.id)
        .order_by(CodeSubmission.created_at.desc())
        .limit(20)
        .all()
    )
    return api_success({"submissions": [r.to_dict() for r in runs]})


@playground_bp.route("/exercises", methods=["GET"])
@role_required("student", "teacher", "admin")
def list_coding_exercises(current_user: User):
    coding_questions = Question.query.filter_by(question_type="coding").all()
    items = []
    for q in coding_questions:
        d = q.to_dict(include_answer=False)
        d["sample_tests"] = (q.test_cases or [])[:2]
        items.append(d)
    return api_success({"exercises": items})

