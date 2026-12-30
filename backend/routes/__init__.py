from routes.auth_routes import auth_bp
from routes.student_routes import student_bp
from routes.assessment_routes import assessment_bp
from routes.examination_routes import examination_bp
from routes.playground_routes import playground_bp
from routes.ai_routes import ai_bp
from routes.teacher_routes import teacher_bp
from routes.admin_routes import admin_bp
from routes.misconception_routes import misconception_bp


def register_blueprints(app):
    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(student_bp, url_prefix="/api/student")
    app.register_blueprint(assessment_bp, url_prefix="/api/assessments")
    app.register_blueprint(examination_bp, url_prefix="/api/examinations")
    app.register_blueprint(playground_bp, url_prefix="/api/playground")
    app.register_blueprint(ai_bp, url_prefix="/api/ai")
    app.register_blueprint(teacher_bp, url_prefix="/api/teacher")
    app.register_blueprint(admin_bp, url_prefix="/api/admin")
    app.register_blueprint(misconception_bp, url_prefix="/api/misconceptions")

