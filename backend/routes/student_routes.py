import os
from datetime import datetime, timezone
from flask import Blueprint, request, send_file
from extensions import db
from models.curriculum import Course, Topic, Resource
from models.evaluation import Assessment, Examination, Result
from models.learning import Progress, Recommendation, StudyPath, CodeSubmission
from models.user import User, StudentProfile
from services.recommendation_engine import generate_study_path
from utils.decorators import role_required
from utils.responses import api_success, api_error

student_bp = Blueprint("student", __name__)


@student_bp.route("/dashboard", methods=["GET"])
@role_required("student")
def student_dashboard(current_user: User):
    study_path = StudyPath.query.filter_by(student_id=current_user.id).first()
    if not study_path:
        ai_data = generate_study_path(current_user.id)
        study_path_dict = ai_data["study_path"]
        recommendations = ai_data["recommendations"]
        weak_areas = ai_data["weak_areas"]
    else:
        study_path_dict = study_path.to_dict()
        recs = (
            Recommendation.query.filter_by(student_id=current_user.id, is_dismissed=False)
            .order_by(Recommendation.priority_score.desc())
            .limit(6)
            .all()
        )
        recommendations = [r.to_dict() for r in recs]
        weak_areas = [
            {
                "topic_id": item.topic_id,
                "topic_title": item.topic.title if item.topic else "",
                "course_title": item.topic.course.title if item.topic and item.topic.course else "",
                "reason": item.reason,
                "priority_label": item.priority_label,
            }
            for item in study_path.items
            if item.priority_label in ("critical_gap", "high") and item.status != "completed"
        ]

    total_topics = Topic.query.join(Course).filter(Course.is_published.is_(True)).count()
    progress_rows = Progress.query.filter_by(student_id=current_user.id).all()
    completed_topics = sum(1 for p in progress_rows if p.status == "completed")
    in_progress_topics = sum(1 for p in progress_rows if p.status == "in_progress")

    results = (
        Result.query.filter_by(student_id=current_user.id)
        .order_by(Result.submitted_at.desc())
        .limit(8)
        .all()
    )
    attempted_assessment_ids = {r.assessment_id for r in results if r.assessment_id}
    all_assessments = Assessment.query.filter_by(is_published=True).all()
    pending_assessments = [
        a.to_dict() for a in all_assessments if a.id not in attempted_assessment_ids
    ]

    examinations = Examination.query.filter_by(is_published=True).all()
    avg_score = round(sum(r.percentage for r in results) / len(results), 1) if results else 0.0
    overall_progress = round((completed_topics / total_topics) * 100, 1) if total_topics else 0.0

    return api_success(
        {
            "student": current_user.to_dict(include_profile=True),
            "overview": {
                "overall_progress": overall_progress,
                "completed_topics": completed_topics,
                "in_progress_topics": in_progress_topics,
                "total_topics": total_topics,
                "pending_assessments_count": len(pending_assessments),
                "average_score": avg_score,
                "assessments_taken": len(results),
            },
            "study_path": study_path_dict,
            "recommendations": recommendations,
            "weak_areas": weak_areas,
            "pending_assessments": pending_assessments[:5],
            "recent_results": [r.to_dict() for r in results[:5]],
            "examinations": [e.to_dict() for e in examinations],
        }
    )


@student_bp.route("/profile", methods=["GET", "PUT"])
@role_required("student")
def student_profile(current_user: User):
    profile = StudentProfile.query.filter_by(user_id=current_user.id).first()
    if not profile:
        profile = StudentProfile(user_id=current_user.id)
        db.session.add(profile)
        db.session.commit()

    if request.method == "GET":
        return api_success({"profile": profile.to_dict(), "user": current_user.to_dict()})

    data = request.get_json(silent=True) or {}
    if "full_name" in data and data["full_name"].strip():
        current_user.full_name = data["full_name"].strip()

    for field in (
        "academic_level",
        "institution",
        "major",
        "skill_level",
        "learning_preference",
        "daily_study_minutes",
        "interests",
        "skills",
        "learning_goal",
        "bio",
    ):
        if field in data:
            setattr(profile, field, data[field])

    profile.onboarding_completed = True
    db.session.commit()

    ai_data = generate_study_path(current_user.id)
    return api_success(
        {
            "profile": profile.to_dict(),
            "user": current_user.to_dict(),
            "study_path": ai_data["study_path"],
            "recommendations": ai_data["recommendations"],
        },
        "Profile updated and personalized study path regenerated.",
    )


@student_bp.route("/study-path", methods=["GET"])
@role_required("student")
def get_study_path(current_user: User):
    study_path = StudyPath.query.filter_by(student_id=current_user.id).first()
    if not study_path:
        ai_data = generate_study_path(current_user.id)
        return api_success(ai_data)
    recs = (
        Recommendation.query.filter_by(student_id=current_user.id, is_dismissed=False)
        .order_by(Recommendation.priority_score.desc())
        .all()
    )
    return api_success(
        {
            "study_path": study_path.to_dict(),
            "recommendations": [r.to_dict() for r in recs],
        }
    )


@student_bp.route("/study-path/refresh", methods=["POST"])
@role_required("student")
def refresh_study_path(current_user: User):
    ai_data = generate_study_path(current_user.id)
    return api_success(ai_data, "AI Study Path refreshed based on your latest performance.")


@student_bp.route("/recommendations", methods=["GET"])
@role_required("student")
def get_recommendations(current_user: User):
    recs = (
        Recommendation.query.filter_by(student_id=current_user.id, is_dismissed=False)
        .order_by(Recommendation.priority_score.desc())
        .all()
    )
    if not recs:
        ai_data = generate_study_path(current_user.id)
        return api_success({"recommendations": ai_data["recommendations"], "weak_areas": ai_data["weak_areas"]})
    return api_success({"recommendations": [r.to_dict() for r in recs]})


@student_bp.route("/recommendations/<int:rec_id>/dismiss", methods=["POST"])
@role_required("student")
def dismiss_recommendation(current_user: User, rec_id: int):
    rec = Recommendation.query.filter_by(id=rec_id, student_id=current_user.id).first()
    if not rec:
        return api_error("Recommendation not found.", 404)
    rec.is_dismissed = True
    db.session.commit()
    return api_success(message="Recommendation dismissed.")


@student_bp.route("/resources/<int:resource_id>/download", methods=["GET"])
@role_required("student", "teacher", "admin")
def download_resource_file(current_user: User, resource_id: int):
    res = Resource.query.get(resource_id)
    if not res or not res.file_path or not os.path.exists(res.file_path):
        return api_error("Uploaded file not found for this resource.", 404)
    filename = os.path.basename(res.file_path).split("_", 1)[-1]
    return send_file(res.file_path, as_attachment=True, download_name=filename)


@student_bp.route("/courses", methods=["GET"])
@role_required("student")
def list_courses(current_user: User):
    courses = Course.query.filter_by(is_published=True).order_by(Course.id.asc()).all()
    progress_rows = Progress.query.filter_by(student_id=current_user.id).all()
    prog_by_topic = {p.topic_id: p for p in progress_rows}

    result = []
    for course in courses:
        c_dict = course.to_dict(include_topics=True)
        completed_count = 0
        for topic in c_dict["topics"]:
            p = prog_by_topic.get(topic["id"])
            topic["student_status"] = p.status if p else "not_started"
            topic["mastery_score"] = round(p.mastery_score, 1) if p else 0.0
            topic["completed_resource_ids"] = p.completed_resource_ids if p else []
            if topic["student_status"] == "completed":
                completed_count += 1
        total_t = len(c_dict["topics"])
        c_dict["completion_percentage"] = round((completed_count / total_t) * 100, 1) if total_t else 0.0
        result.append(c_dict)

    return api_success({"courses": result})


@student_bp.route("/topics/<int:topic_id>", methods=["GET"])
@role_required("student")
def get_topic_detail(current_user: User, topic_id: int):
    topic = Topic.query.get(topic_id)
    if not topic or (topic.course and not topic.course.is_published):
        return api_error("Topic not found.", 404)

    prog = Progress.query.filter_by(student_id=current_user.id, topic_id=topic.id).first()
    data = topic.to_dict(include_resources=True)
    data["progress"] = prog.to_dict() if prog else {
        "status": "not_started",
        "mastery_score": 0.0,
        "completed_resource_ids": [],
        "time_spent_minutes": 0,
    }
    return api_success({"topic": data})


@student_bp.route("/topics/<int:topic_id>/progress", methods=["POST"])
@role_required("student")
def update_topic_progress(current_user: User, topic_id: int):
    topic = Topic.query.get(topic_id)
    if not topic:
        return api_error("Topic not found.", 404)

    data = request.get_json(silent=True) or {}
    prog = Progress.query.filter_by(student_id=current_user.id, topic_id=topic.id).first()
    if not prog:
        prog = Progress(
            student_id=current_user.id,
            course_id=topic.course_id,
            topic_id=topic.id,
            status="in_progress",
            completed_resource_ids=[],
        )
        db.session.add(prog)

    if "resource_id" in data and data["resource_id"]:
        rid = int(data["resource_id"])
        completed_res = list(prog.completed_resource_ids or [])
        if rid not in completed_res:
            completed_res.append(rid)
        prog.completed_resource_ids = completed_res
        if prog.status == "not_started":
            prog.status = "in_progress"

    if "time_spent_minutes" in data:
        prog.time_spent_minutes = (prog.time_spent_minutes or 0) + int(data["time_spent_minutes"])

    new_status = data.get("status")
    if new_status in ("not_started", "in_progress", "completed"):
        prog.status = new_status
        if new_status == "completed":
            prog.completed_at = datetime.now(timezone.utc)
            prog.mastery_score = max(prog.mastery_score or 0.0, 80.0)

    db.session.commit()
    ai_data = generate_study_path(current_user.id)
    return api_success(
        {"progress": prog.to_dict(), "study_path": ai_data["study_path"]},
        "Learning progress updated.",
    )


@student_bp.route("/progress", methods=["GET"])
@role_required("student")
def get_progress_tracking(current_user: User):
    courses = Course.query.filter_by(is_published=True).all()
    progress_rows = Progress.query.filter_by(student_id=current_user.id).all()
    prog_map = {p.topic_id: p for p in progress_rows}

    course_progress = []
    for course in courses:
        total = len(course.topics)
        completed = sum(
            1 for t in course.topics if t.id in prog_map and prog_map[t.id].status == "completed"
        )
        avg_mastery = (
            round(
                sum(prog_map[t.id].mastery_score for t in course.topics if t.id in prog_map) / max(len([t for t in course.topics if t.id in prog_map]), 1),
                1,
            )
            if any(t.id in prog_map for t in course.topics)
            else 0.0
        )
        course_progress.append(
            {
                "course_id": course.id,
                "code": course.code,
                "title": course.title,
                "total_topics": total,
                "completed_topics": completed,
                "completion_percentage": round((completed / total) * 100, 1) if total else 0.0,
                "average_mastery": avg_mastery,
            }
        )

    results = (
        Result.query.filter_by(student_id=current_user.id)
        .order_by(Result.submitted_at.desc())
        .all()
    )
    assessment_results = [r.to_dict() for r in results if r.assessment_id]
    exam_results = [r.to_dict() for r in results if r.examination_id]

    code_runs = CodeSubmission.query.filter_by(student_id=current_user.id).all()
    coding_passed = sum(1 for c in code_runs if c.passed)

    ai_data = generate_study_path(current_user.id)

    return api_success(
        {
            "course_progress": course_progress,
            "topic_progress": [p.to_dict() for p in progress_rows],
            "assessment_results": assessment_results,
            "examination_results": exam_results,
            "coding_stats": {
                "total_runs": len(code_runs),
                "passed_runs": coding_passed,
                "success_rate": round((coding_passed / len(code_runs)) * 100, 1) if code_runs else 0.0,
            },
            "weak_areas": ai_data["weak_areas"],
        }
    )

