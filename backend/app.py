import os
import click
from flask import Flask
from config import DevelopmentConfig
from extensions import db, jwt, cors
from routes import register_blueprints
from utils.responses import api_error, api_success


def create_admin_user(
    email: str,
    password: str,
    full_name: str = "Administrator",
    raise_on_error: bool = False,
    logger=None,
):
    """Shared helper to create an admin account if the email does not exist."""
    from models.user import User

    clean_email = (email or "").strip().lower()
    raw_password = password or ""
    clean_name = (full_name or "Administrator").strip() or "Administrator"

    if not clean_email or not raw_password:
        if raise_on_error:
            raise ValueError("Email and password are required.")
        return None

    if "@" not in clean_email:
        msg = f"Invalid ADMIN_EMAIL '{clean_email}'; skipping admin creation."
        if raise_on_error:
            raise ValueError("A valid email address is required.")
        if logger:
            logger.warning(msg)
        return None

    if len(raw_password) < 6:
        msg = "Admin password must be at least 6 characters; skipping admin creation."
        if raise_on_error:
            raise ValueError("Password must be at least 6 characters.")
        if logger:
            logger.warning(msg)
        return None

    existing = User.query.filter_by(email=clean_email).first()
    if existing:
        if existing.role != "admin":
            warn_msg = (
                f"ADMIN_EMAIL '{clean_email}' already belongs to a non-admin ({existing.role}) account. "
                "Existing account was left unchanged; please use another email for ADMIN_EMAIL."
            )
            if logger:
                logger.warning(warn_msg)
            if raise_on_error:
                raise ValueError(warn_msg)
            return existing
        if raise_on_error:
            raise ValueError(f"An account with email '{clean_email}' already exists.")
        return existing

    admin = User(
        email=clean_email,
        full_name=clean_name,
        role="admin",
        approval_status="approved",
        is_active=True,
    )
    admin.set_password(raw_password)
    db.session.add(admin)
    db.session.commit()
    if logger:
        logger.info("Initial administrator account created for '%s'.", clean_email)
    return admin


def create_app(config_class=DevelopmentConfig):
    app = Flask(__name__)
    app.config.from_object(config_class)

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    db.init_app(app)
    jwt.init_app(app)
    cors.init_app(app, resources={r"/api/*": {"origins": "*"}}, supports_credentials=True)

    @jwt.unauthorized_loader
    def unauthorized_callback(reason):
        return api_error("Authentication token required.", 401)

    @jwt.invalid_token_loader
    def invalid_token_callback(reason):
        return api_error("Invalid authentication token.", 401)

    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        return api_error("Session expired. Please log in again.", 401)

    @app.errorhandler(404)
    def not_found(err):
        return api_error("Resource or endpoint not found.", 404)

    @app.errorhandler(500)
    def server_error(err):
        return api_error("Internal server error.", 500)

    register_blueprints(app)

    @app.route("/api/health", methods=["GET"])
    def health():
        return api_success(
            {"status": "ok", "service": "Aspiro AI Personalized Study Path API"},
            "Aspiro Flask API is running.",
        )

    with app.app_context():
        import models  # noqa: F401
        db.create_all()
        create_admin_user(
            email=app.config.get("ADMIN_EMAIL", ""),
            password=app.config.get("ADMIN_PASSWORD", ""),
            full_name=app.config.get("ADMIN_NAME", "Administrator"),
            raise_on_error=False,
            logger=app.logger,
        )

    @app.cli.command("create-admin")
    @click.option("--email", prompt="Admin email", help="Email address for the administrator account.")
    @click.option("--name", prompt="Full name", help="Full name for the administrator account.")
    @click.option(
        "--password",
        prompt=True,
        hide_input=True,
        confirmation_prompt=True,
        help="Password for the administrator account (min 6 characters).",
    )
    def create_admin_command(email: str, name: str, password: str):
        """Create an administrator account securely from the CLI."""
        try:
            admin = create_admin_user(
                email=email,
                password=password,
                full_name=name,
                raise_on_error=True,
                logger=app.logger,
            )
            click.echo(f"Administrator '{admin.email}' created successfully.")
        except ValueError as exc:
            raise click.ClickException(str(exc)) from exc

    return app


if __name__ == "__main__":
    application = create_app()
    port = int(os.environ.get("PORT", 5001))
    application.run(host="0.0.0.0", port=port, debug=True)
