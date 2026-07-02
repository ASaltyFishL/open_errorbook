import os

from flask import Flask
from flask_cors import CORS
from flask_jwt_extended import JWTManager

from app.config.settings import AppSettings
from app.controllers.ocr_controller import ocr_bp
from app.controllers.pages_controller import pages_bp
from app.controllers.question_controller import question_bp
from app.controllers.auth_controller import auth_bp
from app.controllers.mistake_controller import mistake_bp
from app.controllers.tag_controller import tag_bp
from app.controllers.learning_controller import learning_bp
from app.controllers.recommendation_controller import recommendation_bp
from app.controllers.config_controller import config_bp
from app.controllers.admin_controller import admin_bp
from app.database import init_db, shutdown_session


def create_app() -> Flask:
    settings = AppSettings.from_env()

    app = Flask(
        __name__,
        static_folder=settings.static_folder,
        template_folder=settings.template_folder,
        static_url_path="/static",
    )
    app.config["UPLOAD_FOLDER"] = settings.upload_folder
    app.config["MAX_CONTENT_LENGTH"] = settings.max_content_length
    app.config["JWT_SECRET_KEY"] = settings.jwt_secret
    app.config["JWT_ACCESS_TOKEN_EXPIRES"] = settings.jwt_expiration

    os.makedirs(settings.upload_folder, exist_ok=True)

    # 初始化数据库
    init_db()

    # 每个请求结束后自动清理 session，归还连接到连接池
    app.teardown_appcontext(shutdown_session)

    # 初始化JWT
    JWTManager(app)

    CORS(app)

    app.register_blueprint(pages_bp)
    app.register_blueprint(ocr_bp)
    app.register_blueprint(question_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(mistake_bp)
    app.register_blueprint(tag_bp)
    app.register_blueprint(learning_bp)
    app.register_blueprint(recommendation_bp)
    app.register_blueprint(config_bp)
    app.register_blueprint(admin_bp)

    return app
