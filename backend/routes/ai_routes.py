from flask import Blueprint, request
from extensions import db
from models.learning import AIChatMessage
from models.user import User
from services.rag_service import (
    answer_student_question,
    rag_index,
    get_index_stats,
    get_ai_provider_status,
)
from utils.decorators import role_required
from utils.responses import api_success, api_error

ai_bp = Blueprint("ai", __name__)


@ai_bp.route("/config", methods=["GET"])
@role_required("student", "teacher", "admin")
def ai_config(current_user: User):
    return api_success(get_ai_provider_status())


@ai_bp.route("/ask", methods=["POST"])
@role_required("student", "teacher", "admin")
def ask_assistant(current_user: User):
    data = request.get_json(silent=True) or {}
    question = (data.get("question") or "").strip()
    topic_id = data.get("topic_id")

    if not question:
        return api_error("Please enter a question for the AI Learning Assistant.", 400)

    recent_history = (
        AIChatMessage.query.filter_by(student_id=current_user.id)
        .order_by(AIChatMessage.created_at.desc())
        .limit(6)
        .all()
    )
    history_payload = [
        {"role": m.role, "content": m.content} for m in reversed(recent_history)
    ]

    user_msg = AIChatMessage(
        student_id=current_user.id,
        role="user",
        content=question,
        sources=[],
    )
    db.session.add(user_msg)

    rag_result = answer_student_question(
        question,
        topic_id=int(topic_id) if topic_id else None,
        history=history_payload,
    )

    assistant_msg = AIChatMessage(
        student_id=current_user.id,
        role="assistant",
        content=rag_result["answer"],
        sources=rag_result["sources"],
    )
    db.session.add(assistant_msg)
    db.session.commit()

    return api_success(
        {
            "answer": rag_result["answer"],
            "sources": rag_result["sources"],
            "mode": rag_result["mode"],
            "provider": rag_result.get("provider", "local"),
            "message": assistant_msg.to_dict(),
        }
    )


@ai_bp.route("/history", methods=["GET", "DELETE"])
@role_required("student", "teacher", "admin")
def chat_history(current_user: User):
    if request.method == "DELETE":
        AIChatMessage.query.filter_by(student_id=current_user.id).delete()
        db.session.commit()
        return api_success(message="Conversation history cleared.")

    messages = (
        AIChatMessage.query.filter_by(student_id=current_user.id)
        .order_by(AIChatMessage.created_at.asc())
        .limit(60)
        .all()
    )
    return api_success({"messages": [m.to_dict() for m in messages]})


@ai_bp.route("/reindex", methods=["POST"])
@role_required("teacher", "admin")
def reindex_knowledge(current_user: User):
    count = rag_index.rebuild()
    return api_success({"chunks_indexed": count, "stats": get_index_stats()}, "RAG knowledge index rebuilt.")

