from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity

from app.config.settings import AppSettings
from app.services.question_service import ImageQuestionRecognizer
from app.utils.image_utils import allowed_file

question_bp = Blueprint("question", __name__)

_settings = AppSettings.from_env()
_recognizer = ImageQuestionRecognizer(_settings)


@question_bp.route("/api/recognize-question", methods=["POST"])
@jwt_required()
def recognize_question():
    try:
        if "image" not in request.files:
            return jsonify({"success": False, "error": "没有上传图片"}), 400

        file = request.files["image"]
        if file.filename == "":
            return jsonify({"success": False, "error": "未选择图片"}), 400
        if not allowed_file(file.filename):
            return jsonify({"success": False, "error": "不支持的格式"}), 400

        image_bytes = file.read()
        question_type = request.form.get("question_type", "").strip()
        result = _recognizer.recognize_question_from_image(
            image_bytes=image_bytes,
            question_type_hint=question_type,
        )
        return jsonify(result)
    except Exception as exc:
        return jsonify({"success": False, "error": str(exc)}), 500


@question_bp.route("/api/analyze-question", methods=["POST"])
@jwt_required()
def analyze_question():
    try:
        if "image" not in request.files:
            return jsonify({"success": False, "error": "没有上传图片"}), 400

        file = request.files["image"]
        if file.filename == "":
            return jsonify({"success": False, "error": "未选择图片"}), 400
        if not allowed_file(file.filename):
            return jsonify({"success": False, "error": "不支持的格式"}), 400

        image_bytes = file.read()
        result = _recognizer.analyze_question(image_bytes=image_bytes)
        return jsonify(result)
    except Exception as exc:
        return jsonify({"success": False, "error": str(exc)}), 500
