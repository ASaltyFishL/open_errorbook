import os
from datetime import datetime

from flask import Blueprint, jsonify, request, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity

from app.config.settings import AppSettings
from app.database import get_db
from app.services.ai_optimizer import AIOptimizer
from app.services.config_service import ConfigService
from app.services.ocr_service import OCRService
from app.services.question_service import ImageQuestionRecognizer
from app.utils.image_utils import crop_image_bytes, decode_base64_image

ocr_bp = Blueprint("ocr", __name__)

# .env 基础配置（作为fallback）
_base_settings = AppSettings.from_env()


def _get_user_settings() -> AppSettings:
    """读取当前登录用户在数据库中的激活API 配置，覆盖.env 默认值。
    如果未登录或用户无配置，退回.env 默认。"""
    try:
        user_id = int(get_jwt_identity())
    except Exception:
        return _base_settings
    try:
        db = get_db()
        svc = ConfigService(db)
        return svc.build_user_settings(user_id, _base_settings)
    except Exception:
        return _base_settings


@ocr_bp.route("/api/ocr/check-providers", methods=["GET"])
@jwt_required()
def check_providers():
    settings = _get_user_settings()
    ocr_service = OCRService(settings)

    # 获取用户已配置的 API 列表（带名称）
    user_id = int(get_jwt_identity())
    db = get_db()
    svc = ConfigService(db)
    user_configs = svc.get_user_api_configs(user_id)

    # 按 provider_type 分组，仅返回必要字段
    ocr_providers = []
    ai_providers = []
    for c in user_configs:
        item = {
            "id": c["id"],
            "provider": c["provider"],
            "config_name": c["config_name"],
            "provider_label": c["provider_label"],
            "is_active": c["is_active"],
        }
        if c["provider_type"] == "ocr":
            ocr_providers.append(item)
        elif c["provider_type"] == "ai":
            ai_providers.append(item)

    return jsonify(
        {
            "success": True,
            "baidu_available": ocr_service.baidu_available(),
            "aliyun_available": ocr_service.aliyun_available(),
            "paddle_available": ocr_service.paddle_available(),
            "paddle_mode": ocr_service.paddle_mode(),
            "ocr_providers": ocr_providers,
            "ai_providers": ai_providers,
        }
    )


@ocr_bp.route("/api/upload", methods=["POST"])
@jwt_required()
def upload_image():
    try:
        if "image" not in request.files:
            return jsonify({"success": False, "error": "没有上传图片"}), 400

        file = request.files["image"]
        if file.filename == "":
            return jsonify({"success": False, "error": "文件名为空"}), 400

        file_bytes = file.read()
        original_filename = file.filename or "image.jpg"

        # 尝试上传到 OSS（如果用户配置了的话）
        image_url = None
        try:
            settings = _get_user_settings()
            from app.clients.aliyun_oss_client import AliyunOSSClient
            oss_client = AliyunOSSClient(
                access_key_id=settings.oss_access_key_id,
                access_key_secret=settings.oss_access_key_secret,
                endpoint=settings.oss_endpoint,
                bucket_name=settings.oss_bucket_name,
            )
            if oss_client.enabled:
                image_url = oss_client.upload_bytes(file_bytes, original_filename)
        except Exception as e:
            print(f"[Upload] OSS 上传失败，回退到本地存储: {e}")

        # 回退到本地存储
        if not image_url:
            filename = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{original_filename}"
            filepath = os.path.join(current_app.config["UPLOAD_FOLDER"], filename)
            with open(filepath, "wb") as f:
                f.write(file_bytes)
            image_url = f"/api/uploads/{filename}"

        return jsonify({
            "success": True,
            "image_url": image_url,
            "message": "图片上传成功"
        })
    except Exception as exc:
        return jsonify({"success": False, "error": str(exc)}), 500


@ocr_bp.route("/api/uploads/<path:filename>", methods=["GET"])
def serve_upload(filename):
    """提供本地上传文件的访问"""
    from flask import send_from_directory
    upload_folder = current_app.config.get("UPLOAD_FOLDER", "uploads")
    # 必须用绝对路径，否则 Flask 会相对于 app.root_path 解析
    abs_folder = os.path.abspath(upload_folder)
    return send_from_directory(abs_folder, filename)


@ocr_bp.route("/api/ocr/full", methods=["POST"])
@jwt_required()
def ocr_full_image():
    try:
        data = request.json
        if not data or "image" not in data:
            return jsonify({"success": False, "error": "缺少图片数据"}), 400

        settings = _get_user_settings()
        ocr_service = OCRService(settings)

        image_bytes = decode_base64_image(data["image"])
        provider = data.get("provider", "baidu")
        result = ocr_service.recognize_image(image_bytes, provider)
        return jsonify(result)
    except Exception as exc:
        return jsonify({"success": False, "error": str(exc)}), 500


@ocr_bp.route("/api/ocr/crop", methods=["POST"])
@jwt_required()
def ocr_crop_image():
    try:
        data = request.json
        if not data or "image" not in data or "crop" not in data:
            return jsonify({"success": False, "error": "缺少图片数据或裁剪区域"}), 400

        settings = _get_user_settings()
        ocr_service = OCRService(settings)

        image_bytes = decode_base64_image(data["image"])
        cropped_bytes, _ = crop_image_bytes(image_bytes, data["crop"])
        provider = data.get("provider", "baidu")
        result = ocr_service.recognize_image(cropped_bytes, provider)
        return jsonify(result)
    except Exception as exc:
        return jsonify({"success": False, "error": str(exc)}), 500


@ocr_bp.route("/api/ai/optimize", methods=["POST"])
@jwt_required()
def ai_optimize():
    try:
        data = request.json
        if not data or "text" not in data:
            return jsonify({"success": False, "error": "缺少文本数据"}), 400

        settings = _get_user_settings()
        ai_optimizer = AIOptimizer(settings)

        text = data["text"]
        hint = data.get("hint", "")
        optimized_text = ai_optimizer.optimize_text(text, hint)
        return jsonify(
            {"success": True, "original_text": text, "optimized_text": optimized_text}
        )
    except Exception as exc:
        return jsonify({"success": False, "error": str(exc)}), 500


@ocr_bp.route("/api/ocr/with-ai", methods=["POST"])
@jwt_required()
def ocr_with_ai():
    try:
        data = request.json
        if not data or "image" not in data:
            return jsonify({"success": False, "error": "缺少图片数据"}), 400

        settings = _get_user_settings()
        ocr_service = OCRService(settings)
        ai_optimizer = AIOptimizer(settings)

        image_bytes = decode_base64_image(data["image"])
        provider = data.get("provider", "baidu")
        ai_provider = data.get("ai_provider", "doubao")
        use_ai = data.get("use_ai", True)

        if use_ai and ai_provider != "doubao":
            return jsonify({"success": False, "error": f"暂不支持的AI服务商: {ai_provider}"}), 400

        # 先进行OCR识别
        ocr_result = ocr_service.recognize_image(image_bytes, provider)

        if not ocr_result["success"]:
            return jsonify(ocr_result), 400

        # 如果启用AI优化，则对OCR结果进行优化
        if use_ai:
            text_to_optimize = ocr_result.get("full_text", "") or ocr_result.get("text", "")
            if text_to_optimize:
                optimized_result = ai_optimizer.optimize_text(text_to_optimize)
                ocr_result["ai_optimized_text"] = optimized_result

        return jsonify(ocr_result)
    except Exception as exc:
        return jsonify({"success": False, "error": str(exc)}), 500


@ocr_bp.route("/api/ai/vision", methods=["POST"])
@jwt_required()
def ai_vision_recognition():
    """直接使用AI识别图片内容"""
    try:
        data = request.json
        if not data or "image" not in data:
            return jsonify({"success": False, "error": "缺少图片数据"}), 400

        settings = _get_user_settings()
        provider = data.get("provider", "doubao")
        if provider != "doubao":
            return jsonify({"success": False, "error": f"暂不支持的AI服务商: {provider}"}), 400
        question_recognizer = ImageQuestionRecognizer(settings)

        image_bytes = decode_base64_image(data["image"])
        question_type_hint = data.get("hint", "")

        # 使用AI直接识别图片内容
        result = question_recognizer.recognize_question_from_image(
            image_bytes, question_type_hint
        )
        return jsonify(result)
    except Exception as exc:
        return jsonify({"success": False, "error": str(exc)}), 500
