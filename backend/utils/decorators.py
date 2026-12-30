from functools import wraps
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request
from extensions import db
from models.user import User
from utils.responses import api_error


def role_required(*allowed_roles, allow_pending: bool = False):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            user_id = int(get_jwt_identity())
            user = db.session.get(User, user_id)
            if not user:
                return api_error("User account not found.", 401)
            if not user.is_active:
                return api_error("Your account has been deactivated by an administrator.", 403)
            if not allow_pending and user.role == "teacher" and user.approval_status != "approved":
                if user.approval_status == "rejected":
                    return api_error("Your teacher account request was rejected by an administrator.", 403)
                return api_error("Your teacher account is awaiting administrator approval.", 403)
            if allowed_roles and user.role not in allowed_roles:
                return api_error(
                    f"Access denied. Required role: {', '.join(allowed_roles)}.", 403
                )
            return fn(user, *args, **kwargs)

        return wrapper

    return decorator

