from datetime import datetime, timezone
import bcrypt
from extensions import db


def utcnow():
    return datetime.now(timezone.utc)


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(150), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="student", index=True)  # student | teacher | admin
    approval_status = db.Column(db.String(20), nullable=False, default="approved", index=True)  # approved | pending | rejected
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    student_profile = db.relationship(
        "StudentProfile", backref="user", uselist=False, cascade="all, delete-orphan"
    )
    teacher_profile = db.relationship(
        "TeacherProfile", backref="user", uselist=False, cascade="all, delete-orphan"
    )

    def set_password(self, raw_password: str) -> None:
        salt = bcrypt.gensalt()
        self.password_hash = bcrypt.hashpw(raw_password.encode("utf-8"), salt).decode("utf-8")

    def check_password(self, raw_password: str) -> bool:
        return bcrypt.checkpw(raw_password.encode("utf-8"), self.password_hash.encode("utf-8"))

    def to_dict(self, include_profile: bool = False) -> dict:
        data = {
            "id": self.id,
            "email": self.email,
            "full_name": self.full_name,
            "role": self.role,
            "approval_status": self.approval_status,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
        if include_profile:
            if self.role == "student" and self.student_profile:
                data["profile"] = self.student_profile.to_dict()
            elif self.role == "teacher" and self.teacher_profile:
                data["profile"] = self.teacher_profile.to_dict()
        return data


class StudentProfile(db.Model):
    __tablename__ = "student_profiles"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    academic_level = db.Column(db.String(80), default="Undergraduate")
    institution = db.Column(db.String(150), default="")
    major = db.Column(db.String(120), default="Computer Science")
    skill_level = db.Column(db.String(30), default="beginner")  # beginner | intermediate | advanced
    learning_preference = db.Column(db.String(40), default="hands-on")  # video | reading | hands-on | mixed
    daily_study_minutes = db.Column(db.Integer, default=45)
    interests = db.Column(db.JSON, default=list)  # e.g. ["Python", "SQL", "Machine Learning"]
    skills = db.Column(db.JSON, default=dict)     # e.g. {"Python": 65, "SQL": 40}
    learning_goal = db.Column(db.String(255), default="Master core software & AI skills")
    bio = db.Column(db.Text, default="")
    onboarding_completed = db.Column(db.Boolean, default=False)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "academic_level": self.academic_level,
            "institution": self.institution,
            "major": self.major,
            "skill_level": self.skill_level,
            "learning_preference": self.learning_preference,
            "daily_study_minutes": self.daily_study_minutes,
            "interests": self.interests or [],
            "skills": self.skills or {},
            "learning_goal": self.learning_goal,
            "bio": self.bio or "",
            "onboarding_completed": self.onboarding_completed,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class TeacherProfile(db.Model):
    __tablename__ = "teacher_profiles"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    department = db.Column(db.String(120), default="Computer Science")
    specialization = db.Column(db.String(150), default="Software Engineering & AI")
    qualification = db.Column(db.String(120), default="M.Tech / Ph.D.")
    years_experience = db.Column(db.Integer, default=5)
    bio = db.Column(db.Text, default="")
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "department": self.department,
            "specialization": self.specialization,
            "qualification": self.qualification,
            "years_experience": self.years_experience,
            "bio": self.bio or "",
        }

