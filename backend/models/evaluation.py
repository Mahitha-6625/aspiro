from datetime import datetime, timezone
from extensions import db


def utcnow():
    return datetime.now(timezone.utc)


class Assessment(db.Model):
    __tablename__ = "assessments"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(180), nullable=False)
    description = db.Column(db.Text, default="")
    assessment_type = db.Column(
        db.String(40), nullable=False, default="topic_test"
    )  # initial_diagnostic | skill_assessment | topic_test | practice_test | coding_assessment
    course_id = db.Column(db.Integer, db.ForeignKey("courses.id", ondelete="SET NULL"), nullable=True)
    topic_id = db.Column(db.Integer, db.ForeignKey("topics.id", ondelete="SET NULL"), nullable=True)
    time_limit_minutes = db.Column(db.Integer, default=20)
    passing_score = db.Column(db.Float, default=60.0)
    is_published = db.Column(db.Boolean, default=True, nullable=False)
    created_by = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    course = db.relationship("Course", foreign_keys=[course_id])
    topic = db.relationship("Topic", foreign_keys=[topic_id])
    questions = db.relationship(
        "Question", backref="assessment", cascade="all, delete-orphan",
        foreign_keys="Question.assessment_id"
    )

    def to_dict(self, include_questions: bool = False, include_answers: bool = False) -> dict:
        data = {
            "id": self.id,
            "title": self.title,
            "description": self.description or "",
            "assessment_type": self.assessment_type,
            "course_id": self.course_id,
            "course_title": self.course.title if self.course else "General / Cross-Course",
            "topic_id": self.topic_id,
            "topic_title": self.topic.title if self.topic else None,
            "time_limit_minutes": self.time_limit_minutes,
            "passing_score": self.passing_score,
            "is_published": self.is_published,
            "question_count": len(self.questions),
            "total_marks": sum(q.marks for q in self.questions),
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
        if include_questions:
            data["questions"] = [q.to_dict(include_answer=include_answers) for q in self.questions]
        return data


class Examination(db.Model):
    __tablename__ = "examinations"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(180), nullable=False)
    description = db.Column(db.Text, default="")
    course_id = db.Column(db.Integer, db.ForeignKey("courses.id", ondelete="SET NULL"), nullable=True)
    duration_minutes = db.Column(db.Integer, default=30, nullable=False)
    passing_percentage = db.Column(db.Float, default=60.0)
    scheduled_start = db.Column(db.DateTime, nullable=True)
    scheduled_end = db.Column(db.DateTime, nullable=True)
    is_published = db.Column(db.Boolean, default=True, nullable=False)
    created_by = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    course = db.relationship("Course", foreign_keys=[course_id])
    questions = db.relationship(
        "Question", backref="examination", cascade="all, delete-orphan",
        foreign_keys="Question.examination_id"
    )

    def to_dict(self, include_questions: bool = False, include_answers: bool = False) -> dict:
        data = {
            "id": self.id,
            "title": self.title,
            "description": self.description or "",
            "course_id": self.course_id,
            "course_title": self.course.title if self.course else "Comprehensive",
            "duration_minutes": self.duration_minutes,
            "passing_percentage": self.passing_percentage,
            "scheduled_start": self.scheduled_start.isoformat() if self.scheduled_start else None,
            "scheduled_end": self.scheduled_end.isoformat() if self.scheduled_end else None,
            "is_published": self.is_published,
            "question_count": len(self.questions),
            "total_marks": sum(q.marks for q in self.questions),
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
        if include_questions:
            data["questions"] = [q.to_dict(include_answer=include_answers) for q in self.questions]
        return data


class Question(db.Model):
    __tablename__ = "questions"

    id = db.Column(db.Integer, primary_key=True)
    assessment_id = db.Column(db.Integer, db.ForeignKey("assessments.id", ondelete="CASCADE"), nullable=True, index=True)
    examination_id = db.Column(db.Integer, db.ForeignKey("examinations.id", ondelete="CASCADE"), nullable=True, index=True)
    topic_id = db.Column(db.Integer, db.ForeignKey("topics.id", ondelete="SET NULL"), nullable=True, index=True)
    question_type = db.Column(db.String(30), nullable=False, default="mcq")  # mcq | true_false | coding
    prompt = db.Column(db.Text, nullable=False)
    options = db.Column(db.JSON, default=list)  # list of strings for mcq / true_false
    correct_answer = db.Column(db.Text, default="")
    starter_code = db.Column(db.Text, default="")
    language = db.Column(db.String(30), default="python")
    test_cases = db.Column(db.JSON, default=list)  # [{"input": "...", "expected_output": "..."}]
    marks = db.Column(db.Float, default=1.0, nullable=False)
    difficulty = db.Column(db.String(30), default="beginner")
    explanation = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    topic = db.relationship("Topic", foreign_keys=[topic_id])

    def to_dict(self, include_answer: bool = False) -> dict:
        data = {
            "id": self.id,
            "assessment_id": self.assessment_id,
            "examination_id": self.examination_id,
            "topic_id": self.topic_id,
            "topic_title": self.topic.title if self.topic else None,
            "question_type": self.question_type,
            "prompt": self.prompt,
            "options": self.options or [],
            "starter_code": self.starter_code or "",
            "language": self.language or "python",
            "marks": self.marks,
            "difficulty": self.difficulty,
        }
        if include_answer:
            data["correct_answer"] = self.correct_answer
            data["test_cases"] = self.test_cases or []
            data["explanation"] = self.explanation or ""
        return data


class Result(db.Model):
    __tablename__ = "results"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    assessment_id = db.Column(db.Integer, db.ForeignKey("assessments.id", ondelete="CASCADE"), nullable=True, index=True)
    examination_id = db.Column(db.Integer, db.ForeignKey("examinations.id", ondelete="CASCADE"), nullable=True, index=True)
    score = db.Column(db.Float, nullable=False, default=0.0)
    max_score = db.Column(db.Float, nullable=False, default=0.0)
    percentage = db.Column(db.Float, nullable=False, default=0.0)
    passed = db.Column(db.Boolean, nullable=False, default=False)
    answers_detail = db.Column(db.JSON, default=list)
    topic_breakdown = db.Column(db.JSON, default=dict)
    weak_topic_ids = db.Column(db.JSON, default=list)
    failed_question_ids = db.Column(db.JSON, default=list)
    time_taken_seconds = db.Column(db.Integer, default=0)
    submitted_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    student = db.relationship("User", foreign_keys=[student_id])
    assessment = db.relationship("Assessment", foreign_keys=[assessment_id])
    examination = db.relationship("Examination", foreign_keys=[examination_id])

    def to_dict(self) -> dict:
        title = ""
        kind = "assessment"
        if self.assessment:
            title = self.assessment.title
            kind = self.assessment.assessment_type
        elif self.examination:
            title = self.examination.title
            kind = "examination"

        return {
            "id": self.id,
            "student_id": self.student_id,
            "student_name": self.student.full_name if self.student else "",
            "assessment_id": self.assessment_id,
            "examination_id": self.examination_id,
            "title": title,
            "kind": kind,
            "score": round(self.score, 2),
            "max_score": round(self.max_score, 2),
            "percentage": round(self.percentage, 1),
            "passed": self.passed,
            "answers_detail": self.answers_detail or [],
            "topic_breakdown": self.topic_breakdown or {},
            "weak_topic_ids": self.weak_topic_ids or [],
            "failed_question_ids": self.failed_question_ids or [],
            "time_taken_seconds": self.time_taken_seconds,
            "submitted_at": self.submitted_at.isoformat() if self.submitted_at else None,
        }

