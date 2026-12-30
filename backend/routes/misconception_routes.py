from flask import Blueprint, request
from extensions import db
from models.misconception import MisconceptionDiagnosis
from models.user import User
from services.misconception_catalog import PYTHON_MISCONCEPTIONS
from services.misconception_service import submit_prediction, submit_retry
from utils.decorators import role_required
from utils.responses import api_success, api_error

misconception_bp = Blueprint("misconceptions", __name__)


@misconception_bp.route("/catalog", methods=["GET"])
@role_required("student", "teacher", "admin")
def get_catalog(current_user: User):
    return api_success(
        {
            "misconceptions": [
                {
                    "key": m["key"],
                    "title": m["title"],
                    "description": m["description"],
                }
                for m in PYTHON_MISCONCEPTIONS
            ]
        }
    )


@misconception_bp.route("", methods=["GET"])
@role_required("student")
def list_my_diagnoses(current_user: User):
    status_filter = request.args.get("status")
    query = MisconceptionDiagnosis.query.filter_by(student_id=current_user.id)
    if status_filter == "active":
        query = query.filter(MisconceptionDiagnosis.status.in_(["suspected", "confirmed", "unsure"]))
    elif status_filter in ("suspected", "confirmed", "fixed", "unsure"):
        query = query.filter_by(status=status_filter)

    items = query.order_by(MisconceptionDiagnosis.created_at.desc()).limit(25).all()
    return api_success({"diagnoses": [d.to_dict() for d in items]})


@misconception_bp.route("/<int:diagnosis_id>/predict", methods=["POST"])
@role_required("student")
def predict_output(current_user: User, diagnosis_id: int):
    diagnosis = db.session.get(MisconceptionDiagnosis, diagnosis_id)
    if not diagnosis or diagnosis.student_id != current_user.id:
        return api_error("Misconception diagnosis not found.", 404)

    data = request.get_json(silent=True) or {}
    prediction = data.get("prediction")
    if prediction is None or str(prediction).strip() == "":
        return api_error("Please enter your predicted output.", 400)

    outcome = submit_prediction(diagnosis, str(prediction))
    return api_success(outcome, "Prediction evaluated and explanation generated.")


@misconception_bp.route("/<int:diagnosis_id>/retry", methods=["POST"])
@role_required("student")
def retry_problem(current_user: User, diagnosis_id: int):
    diagnosis = db.session.get(MisconceptionDiagnosis, diagnosis_id)
    if not diagnosis or diagnosis.student_id != current_user.id:
        return api_error("Misconception diagnosis not found.", 404)

    data = request.get_json(silent=True) or {}
    source_code = data.get("source_code") or ""
    if not source_code.strip():
        return api_error("Please enter Python code to test.", 400)

    outcome = submit_retry(diagnosis, source_code)
    msg = (
        "All test cases passed! Misconception marked as fixed."
        if outcome["fixed"]
        else "Some test cases failed. Review the explanation and try again."
    )
    return api_success(outcome, msg)
