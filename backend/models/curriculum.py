from datetime import datetime, timezone
from extensions import db


def utcnow():
    return datetime.now(timezone.utc)


class Course(db.Model):
    __tablename__ = "courses"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(30), unique=True, nullable=False)
    title = db.Column(db.String(160), nullable=False)
    description = db.Column(db.Text, default="")
    category = db.Column(db.String(80), default="Programming")
    difficulty = db.Column(db.String(30), default="beginner")  # beginner | intermediate | advanced
    teacher_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    is_published = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    topics = db.relationship(
        "Topic", backref="course", order_by="Topic.order_index", cascade="all, delete-orphan"
    )
    teacher = db.relationship("User", foreign_keys=[teacher_id])

    def to_dict(self, include_topics: bool = False) -> dict:
        data = {
            "id": self.id,
            "code": self.code,
            "title": self.title,
            "description": self.description or "",
            "category": self.category,
            "difficulty": self.difficulty,
            "teacher_id": self.teacher_id,
            "teacher_name": self.teacher.full_name if self.teacher else "Faculty",
            "is_published": self.is_published,
            "topic_count": len(self.topics),
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
        if include_topics:
            data["topics"] = [t.to_dict(include_resources=True) for t in self.topics]
        return data


class Topic(db.Model):
    __tablename__ = "topics"

    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True)
    title = db.Column(db.String(160), nullable=False)
    description = db.Column(db.Text, default="")
    content_markdown = db.Column(db.Text, default="")
    order_index = db.Column(db.Integer, default=1, nullable=False)
    difficulty = db.Column(db.String(30), default="beginner")
    estimated_minutes = db.Column(db.Integer, default=30)
    tags = db.Column(db.JSON, default=list)
    prerequisite_topic_ids = db.Column(db.JSON, default=list)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    resources = db.relationship(
        "Resource", backref="topic", cascade="all, delete-orphan"
    )

    def to_dict(self, include_resources: bool = False) -> dict:
        data = {
            "id": self.id,
            "course_id": self.course_id,
            "course_title": self.course.title if self.course else "",
            "title": self.title,
            "description": self.description or "",
            "content_markdown": self.content_markdown or "",
            "order_index": self.order_index,
            "difficulty": self.difficulty,
            "estimated_minutes": self.estimated_minutes,
            "tags": self.tags or [],
            "prerequisite_topic_ids": self.prerequisite_topic_ids or [],
            "resource_count": len(self.resources),
        }
        if include_resources:
            data["resources"] = [r.to_dict() for r in self.resources]
        return data


class Resource(db.Model):
    __tablename__ = "resources"

    id = db.Column(db.Integer, primary_key=True)
    topic_id = db.Column(db.Integer, db.ForeignKey("topics.id", ondelete="CASCADE"), nullable=False, index=True)
    title = db.Column(db.String(180), nullable=False)
    resource_type = db.Column(db.String(40), nullable=False, default="notes")  # video | pdf | notes | tutorial | article | practice | coding_exercise
    url = db.Column(db.String(500), default="")
    file_path = db.Column(db.String(500), default="")
    content_text = db.Column(db.Text, default="")
    difficulty = db.Column(db.String(30), default="beginner")
    duration_minutes = db.Column(db.Integer, default=15)
    created_by = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    def to_dict(self) -> dict:
        has_file = bool(self.file_path)
        return {
            "id": self.id,
            "topic_id": self.topic_id,
            "topic_title": self.topic.title if self.topic else "",
            "course_id": self.topic.course_id if self.topic else None,
            "title": self.title,
            "resource_type": self.resource_type,
            "url": self.url or "",
            "has_file": has_file,
            "download_url": f"/api/student/resources/{self.id}/download" if has_file else "",
            "content_text": self.content_text or "",
            "difficulty": self.difficulty,
            "duration_minutes": self.duration_minutes,
            "created_by": self.created_by,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

