from flask import Blueprint, request
from models.evaluation import Assessment, Result
from models.user import User
from services.evaluation_service import evaluate_submission
from utils.decorators import role_required
from utils.responses import api_success, api_error

assessment_bp = Blueprint("assessments", __name__)


@assessment_bp.route("", methods=["GET"])
@role_required("student", "teacher", "admin")
def list_assessments(current_user: User):
    query = Assessment.query
    if current_user.role == "student":
        query = query.filter_by(is_published=True)
    assessments = query.order_by(Assessment.id.asc()).all()

    results_by_aid = {}
    if current_user.role == "student":
        student_results = (
            Result.query.filter_by(student_id=current_user.id)
            .filter(Result.assessment_id.isnot(None))
            .order_by(Result.submitted_at.desc())
            .all()
        )
        for r in student_results:
            if r.assessment_id not in results_by_aid:
                results_by_aid[r.assessment_id] = r.to_dict()

    items = []
    for a in assessments:
        d = a.to_dict(include_questions=False)
        if current_user.role == "student":
            d["latest_result"] = results_by_aid.get(a.id)
        items.append(d)

    return api_success({"assessments": items})


@assessment_bp.route("/<int:assessment_id>", methods=["GET"])
@role_required("student", "teacher", "admin")
def get_assessment(current_user: User, assessment_id: int):
    assessment = Assessment.query.get(assessment_id)
    if not assessment or (current_user.role == "student" and not assessment.is_published):
        return api_error("Assessment not found.", 404)

    include_answers = current_user.role in ("teacher", "admin")
    return api_success(
        {"assessment": assessment.to_dict(include_questions=True, include_answers=include_answers)}
    )


@assessment_bp.route("/<int:assessment_id>/submit", methods=["POST"])
@role_required("student")
def submit_assessment(current_user: User, assessment_id: int):
    assessment = Assessment.query.get(assessment_id)
    if not assessment or not assessment.is_published:
        return api_error("Assessment not found.", 404)

    data = request.get_json(silent=True) or {}
    answers = data.get("answers", [])
    time_taken = int(data.get("time_taken_seconds", 0))

    evaluation = evaluate_submission(
        student_id=current_user.id,
        answers_payload=answers,
        assessment=assessment,
        time_taken_seconds=time_taken,
    )
    return api_success(evaluation, "Assessment evaluated and study path updated.")


@assessment_bp.route("/results", methods=["GET"])
@role_required("student")
def get_my_results(current_user: User):
    results = (
        Result.query.filter_by(student_id=current_user.id)
        .order_by(Result.submitted_at.desc())
        .all()
    )
    return api_success({"results": [r.to_dict() for r in results]})


@assessment_bp.route("/results/<int:result_id>", methods=["GET"])
@role_required("student", "teacher", "admin")
def get_result_detail(current_user: User, result_id: int):
    result = Result.query.get(result_id)
    if not result:
        return api_error("Result not found.", 404)
    if current_user.role == "student" and result.student_id != current_user.id:
        return api_error("Access denied.", 403)
    return api_success({"result": result.to_dict()})

