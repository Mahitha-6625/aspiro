from datetime import datetime, timezone
from extensions import db


def utcnow():
    return datetime.now(timezone.utc)


class MisconceptionDiagnosis(db.Model):
    __tablename__ = "misconception_diagnoses"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    question_id = db.Column(db.Integer, db.ForeignKey("questions.id", ondelete="SET NULL"), nullable=True, index=True)
    result_id = db.Column(db.Integer, db.ForeignKey("results.id", ondelete="SET NULL"), nullable=True, index=True)
    topic_id = db.Column(db.Integer, db.ForeignKey("topics.id", ondelete="SET NULL"), nullable=True, index=True)

    misconception_key = db.Column(db.String(60), nullable=False, index=True)
    misconception_title = db.Column(db.String(160), nullable=False)
    misconception_description = db.Column(db.Text, default="")
    status = db.Column(db.String(20), nullable=False, default="suspected", index=True)  # suspected | confirmed | fixed | unsure
    diagnosis_source = db.Column(db.String(40), default="gemini")

    submitted_code = db.Column(db.Text, default="")
    probe_snippet = db.Column(db.Text, default="")
    misconception_output = db.Column(db.Text, default="")
    expected_output = db.Column(db.Text, default="")
    student_prediction = db.Column(db.Text, default="")
    prediction_matched = db.Column(db.Boolean, default=False)

    explanation = db.Column(db.Text, default="")
    explanation_sources = db.Column(db.JSON, default=list)

    retry_prompt = db.Column(db.Text, default="")
    retry_starter_code = db.Column(db.Text, default="")
    retry_test_cases = db.Column(db.JSON, default=list)
    retry_submitted_code = db.Column(db.Text, default="")

    evidence = db.Column(db.JSON, default=list)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow, nullable=False)
    confirmed_at = db.Column(db.DateTime, nullable=True)
    fixed_at = db.Column(db.DateTime, nullable=True)

    student = db.relationship("User", foreign_keys=[student_id])
    question = db.relationship("Question", foreign_keys=[question_id])
    topic = db.relationship("Topic", foreign_keys=[topic_id])

    def to_dict(self, include_retry_tests: bool = False) -> dict:
        data = {
            "id": self.id,
            "student_id": self.student_id,
            "student_name": self.student.full_name if self.student else "",
            "question_id": self.question_id,
            "result_id": self.result_id,
            "topic_id": self.topic_id,
            "topic_title": self.topic.title if self.topic else None,
            "misconception_key": self.misconception_key,
            "misconception_title": self.misconception_title,
            "misconception_description": self.misconception_description or "",
            "status": self.status,
            "diagnosis_source": self.diagnosis_source,
            "submitted_code": self.submitted_code or "",
            "probe_snippet": self.probe_snippet or "",
            "expected_output": self.expected_output if self.student_prediction else "",
            "student_prediction": self.student_prediction or "",
            "prediction_matched": bool(self.prediction_matched),
            "explanation": self.explanation or "",
            "explanation_sources": self.explanation_sources or [],
            "retry_prompt": self.retry_prompt or "",
            "retry_starter_code": self.retry_starter_code or "",
            "retry_submitted_code": self.retry_submitted_code or "",
            "evidence": self.evidence or [],
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "confirmed_at": self.confirmed_at.isoformat() if self.confirmed_at else None,
            "fixed_at": self.fixed_at.isoformat() if self.fixed_at else None,
        }
        if include_retry_tests:
            data["retry_test_cases"] = self.retry_test_cases or []
        return data
