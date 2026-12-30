from flask import Blueprint, request
from models.evaluation import Examination, Result
from models.user import User
from services.evaluation_service import evaluate_submission
from utils.decorators import role_required
from utils.responses import api_success, api_error

examination_bp = Blueprint("examinations", __name__)


@examination_bp.route("", methods=["GET"])
@role_required("student", "teacher", "admin")
def list_examinations(current_user: User):
    query = Examination.query
    if current_user.role == "student":
        query = query.filter_by(is_published=True)
    exams = query.order_by(Examination.id.asc()).all()

    results_by_eid = {}
    if current_user.role == "student":
        student_results = (
            Result.query.filter_by(student_id=current_user.id)
            .filter(Result.examination_id.isnot(None))
            .order_by(Result.submitted_at.desc())
            .all()
        )
        for r in student_results:
            if r.examination_id not in results_by_eid:
                results_by_eid[r.examination_id] = r.to_dict()

    items = []
    for e in exams:
        d = e.to_dict(include_questions=False)
        if current_user.role == "student":
            d["latest_result"] = results_by_eid.get(e.id)
        items.append(d)

    return api_success({"examinations": items})


@examination_bp.route("/<int:exam_id>", methods=["GET"])
@role_required("student", "teacher", "admin")
def get_examination(current_user: User, exam_id: int):
    exam = Examination.query.get(exam_id)
    if not exam or (current_user.role == "student" and not exam.is_published):
        return api_error("Examination not found.", 404)

    include_answers = current_user.role in ("teacher", "admin")
    return api_success(
        {"examination": exam.to_dict(include_questions=True, include_answers=include_answers)}
    )


@examination_bp.route("/<int:exam_id>/submit", methods=["POST"])
@role_required("student")
def submit_examination(current_user: User, exam_id: int):
    exam = Examination.query.get(exam_id)
    if not exam or not exam.is_published:
        return api_error("Examination not found.", 404)

    data = request.get_json(silent=True) or {}
    answers = data.get("answers", [])
    time_taken = int(data.get("time_taken_seconds", 0))

    evaluation = evaluate_submission(
        student_id=current_user.id,
        answers_payload=answers,
        examination=exam,
        time_taken_seconds=time_taken,
    )
    return api_success(evaluation, "Online examination submitted and automatically graded.")

