"""Standalone demo seed script for Misconception Diagnosis (not auto-run by app.py)."""
from datetime import datetime, timezone
from app import create_app
from extensions import db
from models.curriculum import Course, Topic, Resource
from models.evaluation import Assessment, Question
from models.misconception import MisconceptionDiagnosis
from models.user import User, StudentProfile, TeacherProfile
from services.code_sandbox import execute_code
from services.misconception_catalog import MISCONCEPTION_BY_KEY
from services.rag_service import rag_index


def seed_demo_misconceptions():
    app = create_app()
    with app.app_context():
        teacher = User.query.filter_by(email="demo_teacher@aspiro.edu").first()
        if not teacher:
            teacher = User(
                email="demo_teacher@aspiro.edu",
                full_name="Dr. Meera Krishnan",
                role="teacher",
                approval_status="approved",
                is_active=True,
            )
            teacher.set_password("password123")
            db.session.add(teacher)
            db.session.flush()
            db.session.add(TeacherProfile(user_id=teacher.id))

        student1 = User.query.filter_by(email="demo_student1@aspiro.edu").first()
        if not student1:
            student1 = User(
                email="demo_student1@aspiro.edu",
                full_name="Aarav Sharma",
                role="student",
                approval_status="approved",
                is_active=True,
            )
            student1.set_password("password123")
            db.session.add(student1)
            db.session.flush()
            db.session.add(StudentProfile(user_id=student1.id))

        student2 = User.query.filter_by(email="demo_student2@aspiro.edu").first()
        if not student2:
            student2 = User(
                email="demo_student2@aspiro.edu",
                full_name="Priya Nair",
                role="student",
                approval_status="approved",
                is_active=True,
            )
            student2.set_password("password123")
            db.session.add(student2)
            db.session.flush()
            db.session.add(StudentProfile(user_id=student2.id))

        course = Course.query.filter_by(code="PY-DEMO").first()
        if not course:
            course = Course(
                code="PY-DEMO",
                title="Python Core & Pitfalls",
                description="Hands-on Python fundamentals and common execution pitfalls.",
                category="Programming",
                difficulty="beginner",
                teacher_id=teacher.id,
                is_published=True,
            )
            db.session.add(course)
            db.session.flush()

            topic = Topic(
                course_id=course.id,
                title="Lists, References & Functions",
                description="List aliasing, mutable default arguments, and function return values.",
                content_markdown="In Python, assigning b = a creates an alias to the same list object. Use a.copy() for an independent copy.",
                order_index=1,
                difficulty="beginner",
                tags=["Python", "Lists", "Functions"],
            )
            db.session.add(topic)
            db.session.flush()

            db.session.add(
                Resource(
                    topic_id=topic.id,
                    title="List Aliasing vs Copying Notes",
                    resource_type="notes",
                    content_text="Assigning b = a binds b to the exact same list reference in memory. Mutating b mutates a unless you copy with a.copy() or list(a).",
                    created_by=teacher.id,
                )
            )
            assessment = Assessment(
                title="Python Coding Check",
                assessment_type="coding_assessment",
                course_id=course.id,
                topic_id=topic.id,
                created_by=teacher.id,
            )
            db.session.add(assessment)
            db.session.flush()

            db.session.add(
                Question(
                    assessment_id=assessment.id,
                    topic_id=topic.id,
                    question_type="coding",
                    language="python",
                    prompt="Read space-separated ints into a, copy safely to b, append 99 to b, and print a then b.",
                    test_cases=[{"input": "1 2\n", "expected_output": "[1, 2]\n[1, 2, 99]"}],
                    marks=5.0,
                )
            )
            db.session.flush()

            if MisconceptionDiagnosis.query.count() == 0:
                now = datetime.now(timezone.utc)
                m_alias = MISCONCEPTION_BY_KEY["list_aliasing"]
                m_mut = MISCONCEPTION_BY_KEY["mutable_default_arg"]
                m_range = MISCONCEPTION_BY_KEY["off_by_one_range"]

                true_alias = execute_code("python", m_alias["probe_snippet"])["stdout"].strip()
                true_mut = execute_code("python", m_mut["probe_snippet"])["stdout"].strip()
                true_range = execute_code("python", m_range["probe_snippet"])["stdout"].strip()

                db.session.add_all(
                    [
                        MisconceptionDiagnosis(
                            student_id=student1.id,
                            topic_id=topic.id,
                            misconception_key=m_alias["key"],
                            misconception_title=m_alias["title"],
                            misconception_description=m_alias["description"],
                            status="confirmed",
                            probe_snippet=m_alias["probe_snippet"],
                            misconception_output=m_alias["misconception_output"],
                            expected_output=true_alias,
                            student_prediction=m_alias["misconception_output"],
                            prediction_matched=True,
                            explanation="Assigning b = a copies the reference, not the list object.",
                            retry_prompt=m_alias["retry_problem"]["prompt"],
                            retry_starter_code=m_alias["retry_problem"]["starter_code"],
                            retry_test_cases=m_alias["retry_problem"]["test_cases"],
                            confirmed_at=now,
                            evidence=[{"event": "prediction_submitted", "matched_misconception": True}],
                        ),
                        MisconceptionDiagnosis(
                            student_id=student2.id,
                            topic_id=topic.id,
                            misconception_key=m_mut["key"],
                            misconception_title=m_mut["title"],
                            misconception_description=m_mut["description"],
                            status="suspected",
                            probe_snippet=m_mut["probe_snippet"],
                            misconception_output=m_mut["misconception_output"],
                            expected_output=true_mut,
                            retry_prompt=m_mut["retry_problem"]["prompt"],
                            retry_starter_code=m_mut["retry_problem"]["starter_code"],
                            retry_test_cases=m_mut["retry_problem"]["test_cases"],
                            evidence=[{"event": "diagnosed"}],
                        ),
                        MisconceptionDiagnosis(
                            student_id=student1.id,
                            topic_id=topic.id,
                            misconception_key=m_range["key"],
                            misconception_title=m_range["title"],
                            misconception_description=m_range["description"],
                            status="fixed",
                            probe_snippet=m_range["probe_snippet"],
                            misconception_output=m_range["misconception_output"],
                            expected_output=true_range,
                            student_prediction=m_range["misconception_output"],
                            prediction_matched=True,
                            fixed_at=now,
                            evidence=[{"event": "retry_submitted", "all_passed": True}],
                        ),
                    ]
                )

        db.session.commit()
        rag_index.rebuild()
        print("Demo misconception data seeded.")


if __name__ == "__main__":
    seed_demo_misconceptions()
