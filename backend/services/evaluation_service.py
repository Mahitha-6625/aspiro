from datetime import datetime, timezone
from extensions import db
from models.evaluation import Assessment, Examination, Result
from models.learning import Progress
from models.user import StudentProfile
from services.code_sandbox import evaluate_code_against_tests
from services.misconception_service import diagnose_failed_python_question
from services.recommendation_engine import generate_study_path


def evaluate_submission(
    student_id: int,
    answers_payload: list,
    assessment: Assessment = None,
    examination: Examination = None,
    time_taken_seconds: int = 0,
) -> dict:
    """
    Automated Evaluation Engine:
    Evaluates objective questions (MCQ/True-False) and coding questions,
    computes per-topic mastery breakdown, updates Progress & StudentProfile skills,
    and refreshes the student's AI Personalized Study Path.
    """
    target = assessment or examination
    if not target:
        raise ValueError("Either assessment or examination must be provided.")

    questions = target.questions
    answer_map = {int(item["question_id"]): item.get("answer", "") for item in answers_payload if "question_id" in item}

    total_score = 0.0
    max_score = 0.0
    answers_detail = []
    topic_totals = {}
    failed_question_ids = []
    failed_python_coding = []

    for q in questions:
        max_score += float(q.marks)
        submitted_answer = str(answer_map.get(q.id, "") or "")
        is_correct = False
        earned = 0.0
        test_feedback = None

        if q.question_type in ("mcq", "true_false"):
            expected = (q.correct_answer or "").strip().lower()
            actual = submitted_answer.strip().lower()
            is_correct = bool(expected) and actual == expected
            earned = float(q.marks) if is_correct else 0.0
        elif q.question_type == "coding":
            eval_res = evaluate_code_against_tests(
                q.language or "python", submitted_answer, q.test_cases or []
            )
            test_feedback = eval_res
            total_tests = max(eval_res["total_count"], 1)
            ratio = eval_res["passed_count"] / total_tests
            is_correct = eval_res["all_passed"]
            earned = round(float(q.marks) * ratio, 2)
            if not is_correct and (q.language or "python").strip().lower() == "python":
                failed_python_coding.append((q, submitted_answer, test_feedback))

        total_score += earned
        if not is_correct:
            failed_question_ids.append(q.id)

        if q.topic_id:
            t_entry = topic_totals.setdefault(
                str(q.topic_id),
                {
                    "topic_id": q.topic_id,
                    "topic_title": q.topic.title if q.topic else "",
                    "earned": 0.0,
                    "possible": 0.0,
                    "failed_count": 0,
                },
            )
            t_entry["earned"] += earned
            t_entry["possible"] += float(q.marks)
            if not is_correct:
                t_entry["failed_count"] += 1

        answers_detail.append(
            {
                "question_id": q.id,
                "topic_id": q.topic_id,
                "question_type": q.question_type,
                "prompt": q.prompt,
                "submitted_answer": submitted_answer,
                "correct_answer": q.correct_answer if q.question_type != "coding" else "Passed all test cases",
                "is_correct": is_correct,
                "earned_marks": earned,
                "max_marks": q.marks,
                "explanation": q.explanation or "",
                "test_feedback": test_feedback,
            }
        )

    percentage = round((total_score / max_score) * 100, 1) if max_score > 0 else 0.0
    passing_threshold = (
        assessment.passing_score if assessment else examination.passing_percentage
    )
    passed = percentage >= float(passing_threshold)

    weak_topic_ids = []
    for tid_str, stats in topic_totals.items():
        pct = round((stats["earned"] / stats["possible"]) * 100, 1) if stats["possible"] > 0 else 0.0
        stats["percentage"] = pct
        if pct < 65.0:
            weak_topic_ids.append(stats["topic_id"])

        # Update Progress for each tested topic
        topic_id = stats["topic_id"]
        prog = Progress.query.filter_by(student_id=student_id, topic_id=topic_id).first()
        from models.curriculum import Topic
        topic_obj = db.session.get(Topic, topic_id)
        if topic_obj:
            if not prog:
                prog = Progress(
                    student_id=student_id,
                    course_id=topic_obj.course_id,
                    topic_id=topic_id,
                    status="in_progress",
                )
                db.session.add(prog)
            prog.mastery_score = pct
            if pct >= 75.0:
                prog.status = "completed"
                prog.completed_at = datetime.now(timezone.utc)
            elif prog.status == "not_started":
                prog.status = "in_progress"

    # Update StudentProfile skills summary with latest topic scores
    profile = StudentProfile.query.filter_by(user_id=student_id).first()
    if profile:
        skills = dict(profile.skills or {})
        for stats in topic_totals.values():
            if stats["topic_title"]:
                skills[stats["topic_title"]] = stats["percentage"]
        profile.skills = skills

    result = Result(
        student_id=student_id,
        assessment_id=assessment.id if assessment else None,
        examination_id=examination.id if examination else None,
        score=total_score,
        max_score=max_score,
        percentage=percentage,
        passed=passed,
        answers_detail=answers_detail,
        topic_breakdown=topic_totals,
        weak_topic_ids=weak_topic_ids,
        failed_question_ids=failed_question_ids,
        time_taken_seconds=time_taken_seconds,
    )
    db.session.add(result)
    db.session.commit()

    # Run Misconception Diagnosis for any failed Python coding questions
    diagnoses = []
    for q_obj, code_str, tfb in failed_python_coding:
        diag = diagnose_failed_python_question(
            student_id=student_id,
            question=q_obj,
            submitted_code=code_str,
            test_feedback=tfb,
            result_id=result.id,
        )
        if diag:
            diagnoses.append(diag.to_dict())

    # Automatically refresh personalized AI Study Path & Recommendations
    updated_ai = generate_study_path(student_id)

    return {
        "result": result.to_dict(),
        "diagnoses": diagnoses,
        "updated_study_path": updated_ai["study_path"],
        "recommendations": updated_ai["recommendations"],
        "weak_areas": updated_ai["weak_areas"],
    }

