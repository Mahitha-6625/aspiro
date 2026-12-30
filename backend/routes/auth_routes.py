from flask import Blueprint, request
from flask_jwt_extended import create_access_token
from extensions import db
from models.user import User, StudentProfile, TeacherProfile
from services.recommendation_engine import generate_study_path
from utils.decorators import role_required
from utils.responses import api_success, api_error

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    full_name = (data.get("full_name") or "").strip()
    raw_role = data.get("role")
    role = str(raw_role).strip().lower() if raw_role is not None and str(raw_role).strip() else "student"

    if not email or "@" not in email:
        return api_error("A valid email address is required.", 400)
    if len(password) < 6:
        return api_error("Password must be at least 6 characters.", 400)
    if not full_name:
        return api_error("Full name is required.", 400)
    if role not in ("student", "teacher"):
        return api_error("Self-registration is restricted to student or teacher accounts.", 403)

    if User.query.filter_by(email=email).first():
        return api_error("An account with this email already exists.", 409)

    approval_status = "pending" if role == "teacher" else "approved"
    user = User(
        email=email,
        full_name=full_name,
        role=role,
        approval_status=approval_status,
        is_active=True,
    )
    user.set_password(password)
    db.session.add(user)
    db.session.flush()

    if role == "student":
        profile = StudentProfile(
            user_id=user.id,
            academic_level=data.get("academic_level", ""),
            major=data.get("major", ""),
            skill_level=data.get("skill_level", "beginner"),
            learning_preference=data.get("learning_preference", "mixed"),
            interests=data.get("interests", []),
            learning_goal=data.get("learning_goal", ""),
        )
        db.session.add(profile)
        db.session.commit()
        generate_study_path(user.id)
    else:
        profile = TeacherProfile(
            user_id=user.id,
            department=data.get("department", "Computer Science"),
            specialization=data.get("specialization", "Software & AI"),
        )
        db.session.add(profile)
        db.session.commit()

    token = create_access_token(identity=str(user.id), additional_claims={"role": user.role})
    msg = (
        "Registration successful. Your teacher account is awaiting administrator approval."
        if role == "teacher"
        else "Registration successful."
    )
    return api_success(
        {"access_token": token, "user": user.to_dict(include_profile=True)},
        msg,
        201,
    )


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not email or not password:
        return api_error("Email and password are required.", 400)

    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(password):
        return api_error("Invalid email or password.", 401)
    if not user.is_active:
        return api_error("Account is deactivated. Please contact an administrator.", 403)

    token = create_access_token(identity=str(user.id), additional_claims={"role": user.role})
    return api_success(
        {"access_token": token, "user": user.to_dict(include_profile=True)},
        "Login successful.",
    )


@auth_bp.route("/me", methods=["GET"])
@role_required(allow_pending=True)
def get_me(current_user: User):
    return api_success({"user": current_user.to_dict(include_profile=True)})


@auth_bp.route("/password", methods=["PUT"])
@role_required()
def change_password(current_user: User):
    data = request.get_json(silent=True) or {}
    current_pw = data.get("current_password") or ""
    new_pw = data.get("new_password") or ""

    if not current_user.check_password(current_pw):
        return api_error("Current password is incorrect.", 400)
    if len(new_pw) < 6:
        return api_error("New password must be at least 6 characters.", 400)

    current_user.set_password(new_pw)
    db.session.commit()
    return api_success(message="Password updated successfully.")
