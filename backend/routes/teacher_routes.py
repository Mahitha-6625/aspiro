import os
from uuid import uuid4
from flask import Blueprint, current_app, request
from werkzeug.utils import secure_filename

from extensions import db
from models.curriculum import Course, Topic, Resource
from models.evaluation import Assessment, Examination, Question, Result
from models.learning import Progress
from models.misconception import MisconceptionDiagnosis
from models.user import User
from services.misconception_catalog import PYTHON_MISCONCEPTIONS, UNSURE_FALLBACK
from services.rag_service import rag_index
from utils.decorators import role_required
from utils.responses import api_success, api_error

teacher_bp = Blueprint("teacher", __name__)


@teacher_bp.route("/dashboard", methods=["GET"])
@role_required("teacher", "admin")
def teacher_dashboard(current_user: User):
    courses = Course.query.all() if current_user.role == "admin" else Course.query.filter_by(teacher_id=current_user.id).all()
    course_ids = [c.id for c in courses]
    topics_count = Topic.query.filter(Topic.course_id.in_(course_ids)).count() if course_ids else 0
    resources_count = (
        Resource.query.join(Topic).filter(Topic.course_id.in_(course_ids)).count()
        if course_ids
        else 0
    )
    assessments = Assessment.query.all()
    examinations = Examination.query.all()
    coding_questions_count = Question.query.filter_by(question_type="coding").count()
    results = Result.query.order_by(Result.submitted_at.desc()).limit(20).all()
    students_count = User.query.filter_by(role="student").count()
    avg_score = round(sum(r.percentage for r in results) / len(results), 1) if results else 0.0

    # Misconception Map & Reteach Intelligence from real DB records
    diagnoses = MisconceptionDiagnosis.query.order_by(MisconceptionDiagnosis.updated_at.desc()).all()
    map_buckets = {
        m["key"]: {
            "key": m["key"],
            "title": m["title"],
            "description": m["description"],
            "suspected": 0,
            "confirmed": 0,
            "fixed": 0,
            "unsure": 0,
            "total": 0,
            "student_names": set(),
        }
        for m in PYTHON_MISCONCEPTIONS
    }
    map_buckets["unsure"] = {
        "key": UNSURE_FALLBACK["key"],
        "title": UNSURE_FALLBACK["title"],
        "description": UNSURE_FALLBACK["description"],
        "suspected": 0,
        "confirmed": 0,
        "fixed": 0,
        "unsure": 0,
        "total": 0,
        "student_names": set(),
    }

    for d in diagnoses:
        bucket = map_buckets.get(d.misconception_key) or map_buckets["unsure"]
        if d.status in ("suspected", "confirmed", "fixed", "unsure"):
            bucket[d.status] += 1
        bucket["total"] += 1
        if d.status in ("suspected", "confirmed", "unsure") and d.student:
            bucket["student_names"].add(d.student.full_name)

    misconception_map = []
    for item in map_buckets.values():
        misconception_map.append(
            {
                "key": item["key"],
                "title": item["title"],
                "description": item["description"],
                "suspected": item["suspected"],
                "confirmed": item["confirmed"],
                "fixed": item["fixed"],
                "unsure": item["unsure"],
                "total": item["total"],
                "affected_students": sorted(item["student_names"]),
            }
        )

    active_buckets = [
        m for m in misconception_map if (m["confirmed"] + m["suspected"]) > 0
    ]
    reteach_next = None
    if active_buckets:
        top = max(
            active_buckets,
            key=lambda m: (m["confirmed"] * 3 + m["suspected"], m["total"]),
        )
        reteach_next = {
            "key": top["key"],
            "title": top["title"],
            "description": top["description"],
            "confirmed_count": top["confirmed"],
            "suspected_count": top["suspected"],
            "fixed_count": top["fixed"],
            "affected_students": top["affected_students"],
        }

    evidence_feed = [
        {
            "id": d.id,
            "student_name": d.student.full_name if d.student else "Student",
            "misconception_key": d.misconception_key,
            "misconception_title": d.misconception_title,
            "status": d.status,
            "topic_title": d.topic.title if d.topic else None,
            "student_prediction": d.student_prediction or "",
            "expected_output": d.expected_output or "",
            "prediction_matched": bool(d.prediction_matched),
            "evidence": d.evidence or [],
            "updated_at": d.updated_at.isoformat() if d.updated_at else None,
        }
        for d in diagnoses[:15]
    ]

    setup_checklist = {
        "has_course": len(courses) > 0,
        "has_topic": topics_count > 0,
        "has_coding_question": coding_questions_count > 0,
        "has_student_submission": len(results) > 0,
        "has_diagnosis": len(diagnoses) > 0,
    }

    return api_success(
        {
            "overview": {
                "total_courses": len(courses),
                "total_topics": topics_count,
                "total_resources": resources_count,
                "total_assessments": len(assessments),
                "total_examinations": len(examinations),
                "total_students": students_count,
                "average_score": avg_score,
                "active_diagnoses": sum(1 for d in diagnoses if d.status in ("suspected", "confirmed", "unsure")),
                "fixed_diagnoses": sum(1 for d in diagnoses if d.status == "fixed"),
            },
            "reteach_next": reteach_next,
            "misconception_map": misconception_map,
            "evidence_feed": evidence_feed,
            "setup_checklist": setup_checklist,
            "courses": [c.to_dict() for c in courses],
            "recent_results": [r.to_dict() for r in results[:8]],
        }
    )


def _generate_unique_course_code(title: str) -> str:
    import re
    words = re.findall(r"[A-Za-z0-9]+", title or "")
    prefix = "".join(w[:2].upper() for w in words[:3]) or "CRS"
    prefix = prefix[:8]
    idx = 101
    while True:
        candidate = f"{prefix}{idx}"
        if not Course.query.filter_by(code=candidate).first():
            return candidate
        idx += 1


# --- Course Management ---
@teacher_bp.route("/courses", methods=["GET", "POST"])
@role_required("teacher", "admin")
def manage_courses(current_user: User):
    if request.method == "GET":
        courses = Course.query.order_by(Course.id.asc()).all()
        return api_success({"courses": [c.to_dict(include_topics=True) for c in courses]})

    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    if not title:
        return api_error("Course title is required.", 400)

    code = (data.get("code") or "").strip().upper()
    if not code:
        code = _generate_unique_course_code(title)
    elif Course.query.filter_by(code=code).first():
        return api_error(f"Course code '{code}' already exists.", 409)

    course = Course(
        code=code,
        title=title,
        description=data.get("description", ""),
        category=(data.get("category") or "Programming").strip() or "Programming",
        difficulty=(data.get("difficulty") or "beginner").strip().lower() or "beginner",
        teacher_id=current_user.id,
        is_published=bool(data.get("is_published", True)),
    )
    db.session.add(course)
    db.session.commit()
    rag_index.rebuild()
    return api_success({"course": course.to_dict(include_topics=True)}, "Course created.", 201)


@teacher_bp.route("/courses/<int:course_id>", methods=["PUT", "DELETE"])
@role_required("teacher", "admin")
def update_delete_course(current_user: User, course_id: int):
    course = Course.query.get(course_id)
    if not course:
        return api_error("Course not found.", 404)

    if request.method == "DELETE":
        db.session.delete(course)
        db.session.commit()
        rag_index.rebuild()
        return api_success(message="Course deleted.")

    data = request.get_json(silent=True) or {}
    for field in ("title", "description", "category", "difficulty", "is_published"):
        if field in data:
            setattr(course, field, data[field])
    db.session.commit()
    rag_index.rebuild()
    return api_success({"course": course.to_dict(include_topics=True)}, "Course updated.")


# --- Topic Management ---
@teacher_bp.route("/topics", methods=["GET", "POST"])
@role_required("teacher", "admin")
def manage_topics(current_user: User):
    if request.method == "GET":
        course_id = request.args.get("course_id", type=int)
        query = Topic.query
        if course_id:
            query = query.filter_by(course_id=course_id)
        topics = query.order_by(Topic.course_id.asc(), Topic.order_index.asc()).all()
        return api_success({"topics": [t.to_dict(include_resources=True) for t in topics]})

    data = request.get_json(silent=True) or {}
    course_id = data.get("course_id")
    title = (data.get("title") or "").strip()
    if not course_id or not title:
        return api_error("Course and topic title are required.", 400)
    if not Course.query.get(int(course_id)):
        return api_error("Course not found.", 404)

    raw_order = data.get("order_index")
    if raw_order is None or str(raw_order).strip() == "":
        max_order = (
            db.session.query(db.func.max(Topic.order_index))
            .filter_by(course_id=int(course_id))
            .scalar()
            or 0
        )
        order_index = max_order + 1
    else:
        order_index = int(raw_order)

    raw_minutes = data.get("estimated_minutes")
    estimated_minutes = int(raw_minutes) if raw_minutes not in (None, "") else 30

    topic = Topic(
        course_id=int(course_id),
        title=title,
        description=data.get("description", ""),
        content_markdown=data.get("content_markdown", ""),
        order_index=order_index,
        difficulty=(data.get("difficulty") or "beginner").strip().lower() or "beginner",
        estimated_minutes=estimated_minutes,
        tags=data.get("tags", []),
        prerequisite_topic_ids=data.get("prerequisite_topic_ids", []),
    )
    db.session.add(topic)
    db.session.commit()
    rag_index.rebuild()
    return api_success({"topic": topic.to_dict(include_resources=True)}, "Topic created.", 201)


@teacher_bp.route("/topics/<int:topic_id>", methods=["PUT", "DELETE"])
@role_required("teacher", "admin")
def update_delete_topic(current_user: User, topic_id: int):
    topic = Topic.query.get(topic_id)
    if not topic:
        return api_error("Topic not found.", 404)

    if request.method == "DELETE":
        db.session.delete(topic)
        db.session.commit()
        rag_index.rebuild()
        return api_success(message="Topic deleted.")

    data = request.get_json(silent=True) or {}
    for field in (
        "title",
        "description",
        "content_markdown",
        "order_index",
        "difficulty",
        "estimated_minutes",
        "tags",
        "prerequisite_topic_ids",
    ):
        if field in data:
            setattr(topic, field, data[field])
    db.session.commit()
    rag_index.rebuild()
    return api_success({"topic": topic.to_dict(include_resources=True)}, "Topic updated.")


# --- Resource Management (with file upload + RAG indexing) ---
@teacher_bp.route("/resources", methods=["GET", "POST"])
@role_required("teacher", "admin")
def manage_resources(current_user: User):
    if request.method == "GET":
        topic_id = request.args.get("topic_id", type=int)
        query = Resource.query
        if topic_id:
            query = query.filter_by(topic_id=topic_id)
        resources = query.order_by(Resource.id.desc()).all()
        return api_success({"resources": [r.to_dict() for r in resources]})

    if request.content_type and "multipart/form-data" in request.content_type:
        form = request.form
        topic_id = form.get("topic_id", type=int)
        title = (form.get("title") or "").strip()
        resource_type = form.get("resource_type", "pdf")
        url = form.get("url", "")
        content_text = form.get("content_text", "")
        difficulty = form.get("difficulty", "beginner")
        duration_minutes = form.get("duration_minutes", 15, type=int)

        file_path = ""
        uploaded = request.files.get("file")
        if uploaded and uploaded.filename:
            upload_dir = current_app.config["UPLOAD_FOLDER"]
            os.makedirs(upload_dir, exist_ok=True)
            safe_name = f"{uuid4().hex}_{secure_filename(uploaded.filename)}"
            saved_path = os.path.join(upload_dir, safe_name)
            uploaded.save(saved_path)
            file_path = saved_path
    else:
        data = request.get_json(silent=True) or {}
        topic_id = data.get("topic_id")
        title = (data.get("title") or "").strip()
        resource_type = data.get("resource_type", "notes")
        url = data.get("url", "")
        content_text = data.get("content_text", "")
        difficulty = data.get("difficulty", "beginner")
        duration_minutes = int(data.get("duration_minutes", 15))
        file_path = ""

    if not topic_id or not title:
        return api_error("topic_id and title are required.", 400)
    if not Topic.query.get(int(topic_id)):
        return api_error("Topic not found.", 404)

    res = Resource(
        topic_id=int(topic_id),
        title=title,
        resource_type=resource_type,
        url=url,
        file_path=file_path,
        content_text=content_text,
        difficulty=difficulty,
        duration_minutes=duration_minutes,
        created_by=current_user.id,
    )
    db.session.add(res)
    db.session.commit()
    rag_index.rebuild()
    return api_success({"resource": res.to_dict()}, "Learning resource added and indexed for AI RAG.", 201)


@teacher_bp.route("/resources/<int:resource_id>", methods=["PUT", "DELETE"])
@role_required("teacher", "admin")
def update_delete_resource(current_user: User, resource_id: int):
    res = Resource.query.get(resource_id)
    if not res:
        return api_error("Resource not found.", 404)

    if request.method == "DELETE":
        if res.file_path and os.path.exists(res.file_path):
            try:
                os.remove(res.file_path)
            except OSError:
                pass
        db.session.delete(res)
        db.session.commit()
        rag_index.rebuild()
        return api_success(message="Resource deleted.")

    data = request.get_json(silent=True) or {}
    for field in ("title", "resource_type", "url", "content_text", "difficulty", "duration_minutes"):
        if field in data:
            setattr(res, field, data[field])
    db.session.commit()
    rag_index.rebuild()
    return api_success({"resource": res.to_dict()}, "Resource updated and RAG index rebuilt.")


# --- Question Management ---
@teacher_bp.route("/questions", methods=["GET", "POST"])
@role_required("teacher", "admin")
def manage_questions(current_user: User):
    if request.method == "GET":
        assessment_id = request.args.get("assessment_id", type=int)
        examination_id = request.args.get("examination_id", type=int)
        query = Question.query
        if assessment_id:
            query = query.filter_by(assessment_id=assessment_id)
        if examination_id:
            query = query.filter_by(examination_id=examination_id)
        questions = query.order_by(Question.id.desc()).all()
        return api_success({"questions": [q.to_dict(include_answer=True) for q in questions]})

    data = request.get_json(silent=True) or {}
    prompt = (data.get("prompt") or "").strip()
    if not prompt:
        return api_error("Question prompt is required.", 400)

    q = Question(
        assessment_id=data.get("assessment_id"),
        examination_id=data.get("examination_id"),
        topic_id=data.get("topic_id"),
        question_type=data.get("question_type", "mcq"),
        prompt=prompt,
        options=data.get("options", []),
        correct_answer=data.get("correct_answer", ""),
        starter_code=data.get("starter_code", ""),
        language=data.get("language", "python"),
        test_cases=data.get("test_cases", []),
        marks=float(data.get("marks", 1.0)),
        difficulty=data.get("difficulty", "beginner"),
        explanation=data.get("explanation", ""),
    )
    db.session.add(q)
    db.session.commit()
    return api_success({"question": q.to_dict(include_answer=True)}, "Question created.", 201)


@teacher_bp.route("/questions/<int:question_id>", methods=["PUT", "DELETE"])
@role_required("teacher", "admin")
def update_delete_question(current_user: User, question_id: int):
    q = Question.query.get(question_id)
    if not q:
        return api_error("Question not found.", 404)

    if request.method == "DELETE":
        db.session.delete(q)
        db.session.commit()
        return api_success(message="Question deleted.")

    data = request.get_json(silent=True) or {}
    for field in (
        "topic_id",
        "question_type",
        "prompt",
        "options",
        "correct_answer",
        "starter_code",
        "language",
        "test_cases",
        "marks",
        "difficulty",
        "explanation",
    ):
        if field in data:
            setattr(q, field, data[field])
    db.session.commit()
    return api_success({"question": q.to_dict(include_answer=True)}, "Question updated.")


# --- Assessment & Examination Management ---
@teacher_bp.route("/assessments", methods=["GET", "POST"])
@role_required("teacher", "admin")
def manage_assessments(current_user: User):
    if request.method == "GET":
        items = Assessment.query.order_by(Assessment.id.desc()).all()
        return api_success({"assessments": [a.to_dict(include_questions=True, include_answers=True) for a in items]})

    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    if not title:
        return api_error("Assessment title is required.", 400)

    a = Assessment(
        title=title,
        description=data.get("description", ""),
        assessment_type=data.get("assessment_type", "topic_test"),
        course_id=data.get("course_id") or None,
        topic_id=data.get("topic_id") or None,
        time_limit_minutes=int(data.get("time_limit_minutes", 20)),
        passing_score=float(data.get("passing_score", 60.0)),
        is_published=bool(data.get("is_published", True)),
        created_by=current_user.id,
    )
    db.session.add(a)
    db.session.commit()
    return api_success({"assessment": a.to_dict(include_questions=True)}, "Assessment created.", 201)


@teacher_bp.route("/assessments/<int:assessment_id>", methods=["PUT", "DELETE"])
@role_required("teacher", "admin")
def update_delete_assessment(current_user: User, assessment_id: int):
    a = Assessment.query.get(assessment_id)
    if not a:
        return api_error("Assessment not found.", 404)
    if request.method == "DELETE":
        db.session.delete(a)
        db.session.commit()
        return api_success(message="Assessment deleted.")
    data = request.get_json(silent=True) or {}
    for field in ("title", "description", "assessment_type", "time_limit_minutes", "passing_score", "is_published"):
        if field in data:
            setattr(a, field, data[field])
    db.session.commit()
    return api_success({"assessment": a.to_dict(include_questions=True)}, "Assessment updated.")


@teacher_bp.route("/examinations", methods=["GET", "POST"])
@role_required("teacher", "admin")
def manage_examinations(current_user: User):
    if request.method == "GET":
        items = Examination.query.order_by(Examination.id.desc()).all()
        return api_success({"examinations": [e.to_dict(include_questions=True, include_answers=True) for e in items]})

    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    if not title:
        return api_error("Examination title is required.", 400)

    e = Examination(
        title=title,
        description=data.get("description", ""),
        course_id=data.get("course_id") or None,
        duration_minutes=int(data.get("duration_minutes", 30)),
        passing_percentage=float(data.get("passing_percentage", 60.0)),
        is_published=bool(data.get("is_published", True)),
        created_by=current_user.id,
    )
    db.session.add(e)
    db.session.commit()
    return api_success({"examination": e.to_dict(include_questions=True)}, "Examination created.", 201)


@teacher_bp.route("/examinations/<int:exam_id>", methods=["PUT", "DELETE"])
@role_required("teacher", "admin")
def update_delete_examination(current_user: User, exam_id: int):
    e = Examination.query.get(exam_id)
    if not e:
        return api_error("Examination not found.", 404)
    if request.method == "DELETE":
        db.session.delete(e)
        db.session.commit()
        return api_success(message="Examination deleted.")
    data = request.get_json(silent=True) or {}
    for field in ("title", "description", "duration_minutes", "passing_percentage", "is_published"):
        if field in data:
            setattr(e, field, data[field])
    db.session.commit()
    return api_success({"examination": e.to_dict(include_questions=True)}, "Examination updated.")


# --- Student Performance Monitoring ---
@teacher_bp.route("/students/performance", methods=["GET"])
@role_required("teacher", "admin")
def student_performance(current_user: User):
    students = User.query.filter_by(role="student").order_by(User.full_name.asc()).all()
    total_topics = Topic.query.count()

    from models.learning import CodeSubmission
    report = []
    for stu in students:
        results = Result.query.filter_by(student_id=stu.id).order_by(Result.submitted_at.desc()).all()
        progs = Progress.query.filter_by(student_id=stu.id).all()
        completed = sum(1 for p in progs if p.status == "completed")
        time_spent = sum(p.time_spent_minutes or 0 for p in progs)
        coding_runs = CodeSubmission.query.filter_by(student_id=stu.id).count()
        avg_score = round(sum(r.percentage for r in results) / len(results), 1) if results else 0.0

        weak_topic_ids = set()
        for r in results[:3]:
            for tid in (r.weak_topic_ids or []):
                weak_topic_ids.add(tid)
        weak_topics = [Topic.query.get(tid).title for tid in weak_topic_ids if Topic.query.get(tid)]

        report.append(
            {
                "student_id": stu.id,
                "full_name": stu.full_name,
                "email": stu.email,
                "skill_level": stu.student_profile.skill_level if stu.student_profile else "beginner",
                "completed_topics": completed,
                "total_topics": total_topics,
                "completion_percentage": round((completed / total_topics) * 100, 1) if total_topics else 0.0,
                "assessments_taken": len(results),
                "average_score": avg_score,
                "coding_runs": coding_runs,
                "time_spent_minutes": time_spent,
                "weak_areas": weak_topics,
                "recent_results": [r.to_dict() for r in results[:3]],
                "last_activity": results[0].submitted_at.isoformat() if results else None,
            }
        )

    return api_success({"students": report})

