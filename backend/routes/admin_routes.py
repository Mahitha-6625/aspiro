from flask import Blueprint, request
from extensions import db
from models.curriculum import Course, Topic, Resource
from models.evaluation import Assessment, Examination, Result
from models.learning import Progress, CodeSubmission, AIChatMessage
from models.user import User, StudentProfile, TeacherProfile
from services.rag_service import get_index_stats, rag_index
from utils.decorators import role_required
from utils.responses import api_success, api_error

admin_bp = Blueprint("admin", __name__)


@admin_bp.route("/dashboard", methods=["GET"])
@role_required("admin")
def admin_dashboard(current_user: User):
    total_students = User.query.filter_by(role="student").count()
    total_teachers = User.query.filter_by(role="teacher").count()
    total_admins = User.query.filter_by(role="admin").count()
    total_courses = Course.query.count()
    total_topics = Topic.query.count()
    total_resources = Resource.query.count()
    total_assessments = Assessment.query.count()
    total_examinations = Examination.query.count()

    results = Result.query.order_by(Result.submitted_at.desc()).all()
    avg_score = round(sum(r.percentage for r in results) / len(results), 1) if results else 0.0
    pass_rate = (
        round((sum(1 for r in results if r.passed) / len(results)) * 100, 1) if results else 0.0
    )

    return api_success(
        {
            "stats": {
                "total_students": total_students,
                "total_teachers": total_teachers,
                "total_admins": total_admins,
                "total_courses": total_courses,
                "total_topics": total_topics,
                "total_resources": total_resources,
                "total_assessments": total_assessments,
                "total_examinations": total_examinations,
                "total_submissions": len(results),
                "average_score": avg_score,
                "pass_rate": pass_rate,
            },
            "recent_results": [r.to_dict() for r in results[:10]],
        }
    )


# --- User Management ---
@admin_bp.route("/users", methods=["GET", "POST"])
@role_required("admin")
def manage_users(current_user: User):
    if request.method == "GET":
        role_filter = request.args.get("role")
        query = User.query
        if role_filter in ("student", "teacher", "admin"):
            query = query.filter_by(role=role_filter)
        users = query.order_by(User.created_at.desc()).all()
        return api_success({"users": [u.to_dict(include_profile=True) for u in users]})

    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    full_name = (data.get("full_name") or "").strip()
    password = data.get("password") or "password123"
    role = (data.get("role") or "student").strip().lower()

    if not email or not full_name:
        return api_error("Email and full_name are required.", 400)
    if role not in ("student", "teacher", "admin"):
        return api_error("Invalid role.", 400)
    if User.query.filter_by(email=email).first():
        return api_error("Email already registered.", 409)

    user = User(
        email=email,
        full_name=full_name,
        role=role,
        approval_status="approved",
        is_active=bool(data.get("is_active", True)),
    )
    user.set_password(password)
    db.session.add(user)
    db.session.flush()

    if role == "student":
        db.session.add(StudentProfile(user_id=user.id))
    elif role == "teacher":
        db.session.add(TeacherProfile(user_id=user.id))

    db.session.commit()
    return api_success({"user": user.to_dict(include_profile=True)}, "User created.", 201)


@admin_bp.route("/users/<int:user_id>", methods=["PUT", "DELETE"])
@role_required("admin")
def update_delete_user(current_user: User, user_id: int):
    user = User.query.get(user_id)
    if not user:
        return api_error("User not found.", 404)

    if request.method == "DELETE":
        if user.id == current_user.id:
            return api_error("Cannot delete your own admin account.", 400)
        db.session.delete(user)
        db.session.commit()
        return api_success(message="User deleted.")

    data = request.get_json(silent=True) or {}
    if "full_name" in data and data["full_name"].strip():
        user.full_name = data["full_name"].strip()
    if "is_active" in data:
        if user.id == current_user.id and not data["is_active"]:
            return api_error("Cannot deactivate your own admin account.", 400)
        user.is_active = bool(data["is_active"])
    if "role" in data and data["role"] in ("student", "teacher", "admin"):
        user.role = data["role"]
    if "approval_status" in data and data["approval_status"] in ("pending", "approved", "rejected"):
        user.approval_status = data["approval_status"]

    db.session.commit()
    return api_success({"user": user.to_dict(include_profile=True)}, "User updated.")


@admin_bp.route("/users/<int:user_id>/approve", methods=["POST"])
@role_required("admin")
def approve_user(current_user: User, user_id: int):
    user = db.session.get(User, user_id)
    if not user:
        return api_error("User not found.", 404)
    user.approval_status = "approved"
    user.is_active = True
    if user.role == "teacher" and not user.teacher_profile:
        db.session.add(TeacherProfile(user_id=user.id))
    db.session.commit()
    return api_success({"user": user.to_dict(include_profile=True)}, "Teacher account approved.")


@admin_bp.route("/users/<int:user_id>/reject", methods=["POST"])
@role_required("admin")
def reject_user(current_user: User, user_id: int):
    user = db.session.get(User, user_id)
    if not user:
        return api_error("User not found.", 404)
    if user.id == current_user.id:
        return api_error("Cannot reject your own admin account.", 400)
    user.approval_status = "rejected"
    db.session.commit()
    return api_success({"user": user.to_dict(include_profile=True)}, "Teacher account rejected.")


# --- Content Management ---
@admin_bp.route("/content", methods=["GET"])
@role_required("admin")
def get_all_content(current_user: User):
    courses = Course.query.order_by(Course.id.asc()).all()
    resources = Resource.query.order_by(Resource.id.desc()).all()
    assessments = Assessment.query.order_by(Assessment.id.desc()).all()
    examinations = Examination.query.order_by(Examination.id.desc()).all()

    return api_success(
        {
            "courses": [c.to_dict(include_topics=True) for c in courses],
            "resources": [r.to_dict() for r in resources],
            "assessments": [a.to_dict() for a in assessments],
            "examinations": [e.to_dict() for e in examinations],
        }
    )


@admin_bp.route("/content/course/<int:course_id>/toggle", methods=["PATCH"])
@role_required("admin")
def toggle_course_publish(current_user: User, course_id: int):
    course = Course.query.get(course_id)
    if not course:
        return api_error("Course not found.", 404)
    course.is_published = not course.is_published
    db.session.commit()
    rag_index.rebuild()
    return api_success({"course": course.to_dict()}, "Course visibility updated.")


# --- Analytics & Monitoring ---
@admin_bp.route("/analytics", methods=["GET"])
@role_required("admin")
def system_analytics(current_user: User):
    results = Result.query.all()
    topic_agg = {}
    for res in results:
        for tid_str, stats in (res.topic_breakdown or {}).items():
            title = stats.get("topic_title") or f"Topic {tid_str}"
            entry = topic_agg.setdefault(title, {"attempts": 0, "sum_pct": 0.0, "weak_hits": 0})
            pct = float(stats.get("percentage", 0.0))
            entry["attempts"] += 1
            entry["sum_pct"] += pct
            if pct < 65.0:
                entry["weak_hits"] += 1

    topic_report = [
        {
            "topic": name,
            "attempts": v["attempts"],
            "avg_accuracy": round(v["sum_pct"] / v["attempts"], 1),
            "weak_hits": v["weak_hits"],
        }
        for name, v in topic_agg.items()
    ]
    topic_report.sort(key=lambda x: x["avg_accuracy"])

    return api_success(
        {
            "topic_difficulty_report": topic_report,
            "usage": {
                "active_users": User.query.filter_by(is_active=True).count(),
                "inactive_users": User.query.filter_by(is_active=False).count(),
                "completed_topic_progress": Progress.query.filter_by(status="completed").count(),
                "code_playground_runs": CodeSubmission.query.count(),
                "ai_assistant_messages": AIChatMessage.query.count(),
            },
            "rag_index": get_index_stats(),
        }
    )

