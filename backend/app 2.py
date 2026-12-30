import os
import logging
from flask import Flask, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from config import get_config
from db import init_connection_pool
from middleware.error_handler import register_error_handlers
from routes import register_all_blueprints
from services.mail_service import init_mail
from utils.helpers import format_response

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] %(levelname)s in %(module)s: %(message)s"
)
logger = logging.getLogger("aspiro")

def create_app(config_class=None):
    app = Flask(__name__)
    
    # Load configuration
    cfg = config_class or get_config()
    app.config.from_object(cfg)

    # Initialize Flask-Mail
    init_mail(app)

    # Initialize CORS
    CORS(app, resources={r"/api/*": {"origins": "*"}}, supports_credentials=True)

    # Initialize JWT Manager
    jwt = JWTManager(app)

    @jwt.unauthorized_loader
    def unauthorized_callback(callback):
        return format_response(False, message="Missing Authorization Header with Bearer token.", status_code=401)

    @jwt.invalid_token_loader
    def invalid_token_callback(callback):
        return format_response(False, message="Signature verification failed or invalid token format.", status_code=401)

    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        return format_response(False, message="The token has expired. Please log in again.", status_code=401)

    # Register Global Error Handlers
    register_error_handlers(app)

    # Register Blueprints
    register_all_blueprints(app)

    # Health Check Endpoint
    @app.route("/api/health", methods=["GET"])
    def health_check():
        return format_response(
            True,
            data={"status": "healthy", "service": "Aspiro AI Learning API", "version": "1.0.0"},
            message="Aspiro Backend is running smoothly."
        )

    # Initialize DB connection pool on app startup
    with app.app_context():
        try:
            init_connection_pool()
        except Exception as e:
            logger.warning(f"Database pool warning on startup: {e}")

    return app

app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
