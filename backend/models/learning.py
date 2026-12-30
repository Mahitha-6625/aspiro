from datetime import datetime, timezone
from extensions import db


def utcnow():
    return datetime.now(timezone.utc)


class Progress(db.Model):
    __tablename__ = "progress"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    course_id = db.Column(db.Integer, db.ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True)
    topic_id = db.Column(db.Integer, db.ForeignKey("topics.id", ondelete="CASCADE"), nullable=False, index=True)
    status = db.Column(db.String(30), default="not_started", nullable=False)  # not_started | in_progress | completed
    mastery_score = db.Column(db.Float, default=0.0)
    completed_resource_ids = db.Column(db.JSON, default=list)
    time_spent_minutes = db.Column(db.Integer, default=0)
    last_accessed_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow, nullable=False)
    completed_at = db.Column(db.DateTime, nullable=True)

    __table_args__ = (
        db.UniqueConstraint("student_id", "topic_id", name="uq_student_topic_progress"),
    )

    topic = db.relationship("Topic", foreign_keys=[topic_id])
    course = db.relationship("Course", foreign_keys=[course_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "student_id": self.student_id,
            "course_id": self.course_id,
            "course_title": self.course.title if self.course else "",
            "topic_id": self.topic_id,
            "topic_title": self.topic.title if self.topic else "",
            "status": self.status,
            "mastery_score": round(self.mastery_score, 1),
            "completed_resource_ids": self.completed_resource_ids or [],
            "time_spent_minutes": self.time_spent_minutes,
            "last_accessed_at": self.last_accessed_at.isoformat() if self.last_accessed_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }


class Recommendation(db.Model):
    __tablename__ = "recommendations"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    topic_id = db.Column(db.Integer, db.ForeignKey("topics.id", ondelete="CASCADE"), nullable=False)
    resource_id = db.Column(db.Integer, db.ForeignKey("resources.id", ondelete="SET NULL"), nullable=True)
    priority_score = db.Column(db.Float, default=0.5, nullable=False)
    category = db.Column(db.String(40), default="next_milestone")  # weak_topic | skill_gap | next_milestone | interest_match
    reason = db.Column(db.Text, default="")
    is_dismissed = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    topic = db.relationship("Topic", foreign_keys=[topic_id])
    resource = db.relationship("Resource", foreign_keys=[resource_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "student_id": self.student_id,
            "topic_id": self.topic_id,
            "topic_title": self.topic.title if self.topic else "",
            "course_id": self.topic.course_id if self.topic else None,
            "course_title": self.topic.course.title if self.topic and self.topic.course else "",
            "difficulty": self.topic.difficulty if self.topic else "beginner",
            "estimated_minutes": self.topic.estimated_minutes if self.topic else 30,
            "resource_id": self.resource_id,
            "resource": self.resource.to_dict() if self.resource else None,
            "priority_score": round(self.priority_score, 3),
            "category": self.category,
            "reason": self.reason,
            "is_dismissed": self.is_dismissed,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class StudyPath(db.Model):
    __tablename__ = "study_paths"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    title = db.Column(db.String(180), default="Personalized AI Study Path")
    goal = db.Column(db.String(255), default="")
    summary = db.Column(db.Text, default="")
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    items = db.relationship(
        "StudyPathItem", backref="study_path", order_by="StudyPathItem.step_order", cascade="all, delete-orphan"
    )

    def to_dict(self) -> dict:
        total = len(self.items)
        completed = sum(1 for item in self.items if item.status == "completed")
        return {
            "id": self.id,
            "student_id": self.student_id,
            "title": self.title,
            "goal": self.goal,
            "summary": self.summary,
            "total_steps": total,
            "completed_steps": completed,
            "completion_percentage": round((completed / total) * 100, 1) if total else 0.0,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "items": [item.to_dict() for item in self.items],
        }


class StudyPathItem(db.Model):
    __tablename__ = "study_path_items"

    id = db.Column(db.Integer, primary_key=True)
    study_path_id = db.Column(db.Integer, db.ForeignKey("study_paths.id", ondelete="CASCADE"), nullable=False, index=True)
    topic_id = db.Column(db.Integer, db.ForeignKey("topics.id", ondelete="CASCADE"), nullable=False)
    step_order = db.Column(db.Integer, nullable=False, default=1)
    status = db.Column(db.String(30), default="pending", nullable=False)  # pending | in_progress | completed
    priority_label = db.Column(db.String(30), default="recommended")  # critical_gap | high | recommended | enrichment
    priority_score = db.Column(db.Float, default=0.5)
    reason = db.Column(db.Text, default="")
    estimated_minutes = db.Column(db.Integer, default=30)

    topic = db.relationship("Topic", foreign_keys=[topic_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "study_path_id": self.study_path_id,
            "topic_id": self.topic_id,
            "topic_title": self.topic.title if self.topic else "",
            "course_id": self.topic.course_id if self.topic else None,
            "course_title": self.topic.course.title if self.topic and self.topic.course else "",
            "difficulty": self.topic.difficulty if self.topic else "beginner",
            "step_order": self.step_order,
            "status": self.status,
            "priority_label": self.priority_label,
            "priority_score": round(self.priority_score, 3),
            "reason": self.reason,
            "estimated_minutes": self.estimated_minutes,
        }


class AIChatMessage(db.Model):
    __tablename__ = "ai_chat_messages"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    role = db.Column(db.String(20), nullable=False)  # user | assistant
    content = db.Column(db.Text, nullable=False)
    sources = db.Column(db.JSON, default=list)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "student_id": self.student_id,
            "role": self.role,
            "content": self.content,
            "sources": self.sources or [],
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class CodeSubmission(db.Model):
    __tablename__ = "code_submissions"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    topic_id = db.Column(db.Integer, db.ForeignKey("topics.id", ondelete="SET NULL"), nullable=True)
    language = db.Column(db.String(30), nullable=False, default="python")
    source_code = db.Column(db.Text, nullable=False)
    stdin_data = db.Column(db.Text, default="")
    stdout_output = db.Column(db.Text, default="")
    stderr_output = db.Column(db.Text, default="")
    exit_code = db.Column(db.Integer, default=0)
    passed = db.Column(db.Boolean, default=True)
    execution_ms = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    topic = db.relationship("Topic", foreign_keys=[topic_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "student_id": self.student_id,
            "topic_id": self.topic_id,
            "topic_title": self.topic.title if self.topic else "Free Practice",
            "language": self.language,
            "source_code": self.source_code,
            "stdin_data": self.stdin_data or "",
            "stdout_output": self.stdout_output or "",
            "stderr_output": self.stderr_output or "",
            "exit_code": self.exit_code,
            "passed": self.passed,
            "execution_ms": self.execution_ms,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

