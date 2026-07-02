import traceback
from io import BytesIO
from flask import Blueprint, jsonify, request, current_app, send_file
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy.orm import Session

from app.config.settings import AppSettings
from app.database import get_db
from app.services.config_service import ConfigService
from app.services.mistake_service import MistakeService
from app.utils.image_utils import decode_base64_image

mistake_bp = Blueprint("mistake", __name__)

_base_settings = AppSettings.from_env()


def _resign_oss_url(image_path: str | None, user_id: int) -> str | None:
    """若 image_path 是未签名的 plain OSS URL，则重新生成签名 URL"""
    if not image_path or not image_path.startswith("https://"):
        return image_path
    
    if "OSSAccessKeyId=" in image_path or "Signature=" in image_path:
        return image_path
    try:
        from app.clients.aliyun_oss_client import AliyunOSSClient
        db = get_db()
        svc = ConfigService(db)
        settings = svc.build_user_settings(user_id, _base_settings)
        client = AliyunOSSClient(
            access_key_id=settings.oss_access_key_id,
            access_key_secret=settings.oss_access_key_secret,
            endpoint=settings.oss_endpoint,
            bucket_name=settings.oss_bucket_name,
        )
        return client.resign_url(image_path) or image_path
    except Exception:
        return image_path

@mistake_bp.route("/api/mistakes", methods=["POST"])
@jwt_required()
def create_mistake():
    """创建错题"""
    try:
        user_id = int(get_jwt_identity())
        data = request.json
        
        if not data:
            return jsonify({"success": False, "error": "缺少请求数据"}), 400
        
        question = data.get("question")
        correct_answer = data.get("correct_answer") or data.get("answer")  # 兼容旧API
        analysis = data.get("analysis")
        options = data.get("options")#暂时废弃，换成了tag
        user_wrong_answer = data.get("user_wrong_answer")
        difficulty = data.get("difficulty", 3)
        source = data.get("source", "manual")
        image_path = data.get("image_path")
        tags = data.get("tags", [])
        
        if not question or not correct_answer:
            return jsonify({"success": False, "error": "题目和答案不能为空"}), 400
        
        db: Session = get_db()
        mistake_service = MistakeService(db)
        
        mistake = mistake_service.create_mistake(
            user_id=user_id,
            question=question,
            correct_answer=correct_answer,
            analysis=analysis,
            options=options,
            user_wrong_answer=user_wrong_answer,
            difficulty=difficulty,
            source=source,
            image_path=image_path,
            tags=tags
        )
        
        return jsonify({
            "success": True,
            "message": "错题创建成功",
            "mistake": {
                "id": mistake.id,
                "question": mistake.question,
                "correct_answer": mistake.correct_answer,
                "options": mistake.options,
                "user_wrong_answer": mistake.user_wrong_answer,
                "analysis": mistake.analysis,
                "difficulty": mistake.difficulty,
                "source": mistake.source,
                "image_path": _resign_oss_url(mistake.image_path, user_id),
                "created_at": mistake.created_at.isoformat(),
                "tags": [tag.tag.name for tag in mistake.tags]
            }
        }), 201
        
    except Exception as e:
        return jsonify({"success": False, "error": "创建错题失败"}), 500

@mistake_bp.route("/api/mistakes", methods=["GET"])
@jwt_required()
def get_mistakes():
    """获取错题列表"""
    try:
        user_id = int(get_jwt_identity())
        question_type = request.args.get("question_type")
        error_reason = request.args.get("error_reason")
        difficulty = request.args.get("difficulty", type=int)
        start_date = request.args.get("start_date")
        end_date = request.args.get("end_date")
        keyword = request.args.get("keyword")
        tag_name = request.args.get("tag_name")
        is_archived = request.args.get("is_archived", "false").lower() == "true"
        page = int(request.args.get("page", 1))
        page_size = int(request.args.get("page_size", 20))
        
        db: Session = get_db()
        mistake_service = MistakeService(db)
        
        result = mistake_service.get_mistakes_by_user(
            user_id=user_id,
            question_type=question_type,
            error_reason=error_reason,
            difficulty=difficulty,
            start_date=start_date,
            end_date=end_date,
            keyword=keyword,
            tag_name=tag_name,
            is_archived=is_archived,
            page=page,
            page_size=page_size
        )
        
        mistakes = result["items"]
        total = result["total"]
        
        return jsonify({
            "success": True,
            "total": total,
            "mistakes": [{
                "id": m.id,
                "question": m.question,
                "correct_answer": m.correct_answer,
                "options": m.options,
                "user_wrong_answer": m.user_wrong_answer,
                "analysis": m.analysis,
                "difficulty": m.difficulty,
                "source": m.source,
                "image_path": _resign_oss_url(m.image_path, user_id),
                "created_at": m.created_at.isoformat(),
                "tags": [tag.tag.name for tag in m.tags]
            } for m in mistakes]
        }), 200
        
    except Exception as e:
        return jsonify({"success": False, "error": "获取错题列表失败"}), 500

@mistake_bp.route("/api/mistakes/<int:mistake_id>", methods=["GET"])
@jwt_required()
def get_mistake(mistake_id):
    """获取错题详情"""
    try:
        user_id = int(get_jwt_identity())
        db: Session = get_db()
        mistake_service = MistakeService(db)
        
        mistake = mistake_service.get_mistake_by_id(mistake_id, user_id)
        if not mistake:
            return jsonify({"success": False, "error": "错题不存在"}), 404
        
        return jsonify({
            "success": True,
            "mistake": {
                "id": mistake.id,
                "question": mistake.question,
                "correct_answer": mistake.correct_answer,
                "options": mistake.options,
                "user_wrong_answer": mistake.user_wrong_answer,
                "analysis": mistake.analysis,
                "difficulty": mistake.difficulty,
                "source": mistake.source,
                "image_path": _resign_oss_url(mistake.image_path, user_id),
                "is_archived": mistake.is_archived,
                "created_at": mistake.created_at.isoformat(),
                "updated_at": mistake.updated_at.isoformat(),
                "tags": [tag.tag.name for tag in mistake.tags]
            }
        }), 200
        
    except Exception as e:
        return jsonify({"success": False, "error": "获取错题详情失败"}), 500

@mistake_bp.route("/api/mistakes/<int:mistake_id>", methods=["PUT"])
@jwt_required()
def update_mistake(mistake_id):
    """更新错题"""
    try:
        user_id = int(get_jwt_identity())
        data = request.json
        
        if not data:
            return jsonify({"success": False, "error": "缺少请求数据"}), 400
        
        db: Session = get_db()
        mistake_service = MistakeService(db)
        
        mistake = mistake_service.update_mistake(
            mistake_id=mistake_id,
            user_id=user_id,
            question=data.get("question"),
            correct_answer=data.get("correct_answer") or data.get("answer"),
            analysis=data.get("analysis"),
            options=data.get("options"),
            user_wrong_answer=data.get("user_wrong_answer"),
            difficulty=data.get("difficulty"),
            tags=data.get("tags"),
            image_path=data.get("image_path")
        )
        
        return jsonify({
            "success": True,
            "message": "错题更新成功",
            "mistake": {
                "id": mistake.id,
                "question": mistake.question,
                "correct_answer": mistake.correct_answer,
                "options": mistake.options,
                "user_wrong_answer": mistake.user_wrong_answer,
                "analysis": mistake.analysis,
                "difficulty": mistake.difficulty,
                "source": mistake.source,
                "image_path": _resign_oss_url(mistake.image_path, user_id),
                "tags": [tag.tag.name for tag in mistake.tags]
            }
        }), 200
        
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception as e:
        return jsonify({"success": False, "error": "更新错题失败"}), 500

@mistake_bp.route("/api/mistakes/<int:mistake_id>", methods=["DELETE"])
@jwt_required()
def delete_mistake(mistake_id):
    """删除错题"""
    try:
        user_id = int(get_jwt_identity())
        db: Session = get_db()
        mistake_service = MistakeService(db)
        
        mistake_service.delete_mistake(mistake_id, user_id)
        
        return jsonify({"success": True, "message": "错题删除成功"}), 200
        
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception as e:
        return jsonify({"success": False, "error": "删除错题失败"}), 500

@mistake_bp.route("/api/mistakes/<int:mistake_id>/archive", methods=["POST"])
@jwt_required()
def archive_mistake(mistake_id):
    """归档错题"""
    try:
        user_id = int(get_jwt_identity())
        db: Session = get_db()
        mistake_service = MistakeService(db)
        
        mistake = mistake_service.archive_mistake(mistake_id, user_id)
        
        return jsonify({"success": True, "message": "错题归档成功"}), 200
        
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception as e:
        return jsonify({"success": False, "error": "归档错题失败"}), 500

@mistake_bp.route("/api/mistakes/<int:mistake_id>/unarchive", methods=["POST"])
@jwt_required()
def unarchive_mistake(mistake_id):
    """取消归档错题"""
    try:
        user_id = int(get_jwt_identity())
        db: Session = get_db()
        mistake_service = MistakeService(db)
        
        mistake = mistake_service.unarchive_mistake(mistake_id, user_id)
        
        return jsonify({"success": True, "message": "取消归档成功"}), 200
        
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception as e:
        return jsonify({"success": False, "error": "取消归档失败"}), 500

@mistake_bp.route("/api/mistakes/search", methods=["GET"])
@jwt_required()
def search_mistakes():
    """搜索错题"""
    try:
        user_id = int(get_jwt_identity())
        keyword = request.args.get("keyword", "")
        page = int(request.args.get("page", 1))
        page_size = int(request.args.get("page_size", 20))
        
        if not keyword:
            return jsonify({"success": False, "error": "搜索关键词不能为空"}), 400
        
        db: Session = get_db()
        mistake_service = MistakeService(db)
        
        mistakes = mistake_service.search_mistakes(
            user_id=user_id,
            keyword=keyword,
            page=page,
            page_size=page_size
        )
        
        return jsonify({
            "success": True,
            "mistakes": [{
                "id": m.id,
                "question": m.question,
                "correct_answer": m.correct_answer,
                "created_at": m.created_at.isoformat()
            } for m in mistakes]
        }), 200
        
    except Exception as e:
        return jsonify({"success": False, "error": "搜索错题失败"}), 500

@mistake_bp.route("/api/mistakes/process-image", methods=["POST"])
@jwt_required()
def process_image_mistake():
    """处理图片错题"""
    try:
        user_id = int(get_jwt_identity())
        data = request.json
        
        if not data or "image" not in data:
            return jsonify({"success": False, "error": "缺少图片数据"}), 400
        
        image_bytes = decode_base64_image(data["image"])
        provider = data.get("provider", "paddle")
        use_ai = data.get("use_ai", True)
        category = data.get("category")
        tags = data.get("tags", [])
        
        db: Session = get_db()
        mistake_service = MistakeService(db)
        
        result = mistake_service.process_image_mistake(
            user_id=user_id,
            image_bytes=image_bytes,
            provider=provider,
            use_ai=use_ai,
            category=category,
            tags=tags
        )
        
        return jsonify(result), 200
        
    except Exception as e:
        return jsonify({"success": False, "error": "处理图片错题失败"}), 500

@mistake_bp.route("/api/mistakes/export", methods=["GET"])
@jwt_required()
def export_mistakes():
    """导出错题"""
    try:
        user_id = int(get_jwt_identity())
        format = request.args.get("format", "json")
        question_type = request.args.get("question_type") or request.args.get("category")
        
        db: Session = get_db()
        mistake_service = MistakeService(db)
        
        data = mistake_service.export_mistakes(
            user_id=user_id,
            format=format,
            question_type=question_type
        )

        if format == "xlsx":
            return send_file(
                BytesIO(data),
                as_attachment=True,
                download_name="mistakes_export.xlsx",
                mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
        
        return jsonify({"success": True, "data": data}), 200
        
    except Exception as e:
        return jsonify({"success": False, "error": "导出错题失败"}), 500

@mistake_bp.route("/api/mistakes/import", methods=["POST"])
@jwt_required()
def import_mistakes():
    """导入错题"""
    try:
        user_id = int(get_jwt_identity())
        db: Session = get_db()
        mistake_service = MistakeService(db)

        if "file" in request.files:
            upload = request.files["file"]
            if not upload.filename:
                return jsonify({"success": False, "error": "未选择导入文件"}), 400
            if not upload.filename.lower().endswith(".xlsx"):
                return jsonify({"success": False, "error": "仅支持导入 xlsx 文件"}), 400
            items = mistake_service.parse_excel_import(upload.read())
        else:
            data = request.json

            if not data or "items" not in data:
                return jsonify({"success": False, "error": "缺少导入数据"}), 400

            items = data["items"]

        if not isinstance(items, list) or len(items) == 0:
            return jsonify({"success": False, "error": "导入数据为空"}), 400

        if len(items) > 500:
            return jsonify({"success": False, "error": "单次最多导入500条"}), 400

        result = mistake_service.import_mistakes(user_id=user_id, items=items)

        return jsonify({
            "success": True,
            "message": f"成功导入{result['success_count']}条，跳过{result['skip_count']}条",
            **result
        }), 200

    except Exception as e:
        return jsonify({"success": False, "error": "导入错题失败"}), 500

@mistake_bp.route("/api/mistakes/statistics", methods=["GET"])
@jwt_required()
def get_dashboard_statistics():
    """获取仪表盘统计数据"""
    try:
        user_id = int(get_jwt_identity())
        db: Session = get_db()
        mistake_service = MistakeService(db)
        
        stats = mistake_service.get_dashboard_statistics(user_id)
        
        return jsonify({"success": True, "statistics": stats}), 200
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "error": "获取统计数据失败"}), 500

@mistake_bp.route("/api/mistakes/analysis", methods=["GET"])
@jwt_required()
def get_analysis_statistics():
    """获取数据分析统计"""
    try:
        user_id = int(get_jwt_identity())
        start_date_raw = request.args.get("start_date")
        end_date_raw = request.args.get("end_date")
        question_type = request.args.get("question_type")
        error_reason = request.args.get("error_reason")

        def _parse_iso_datetime(value: str):
            if not value:
                return None
            try:
                # 支持 ISO8601，兼容带 Z 的格式
                from datetime import datetime
                v = value.strip()
                if v.endswith("Z"):
                    v = v[:-1] + "+00:00"
                return datetime.fromisoformat(v).replace(tzinfo=None)
            except Exception:
                return None

        start_date = _parse_iso_datetime(start_date_raw)
        end_date = _parse_iso_datetime(end_date_raw)

        db: Session = get_db()
        mistake_service = MistakeService(db)

        stats = mistake_service.get_analysis_statistics(
            user_id,
            start_date=start_date,
            end_date=end_date,
            question_type=question_type,
            error_reason=error_reason,
        )
        
        return jsonify({"success": True, "data": stats}), 200
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "error": "获取分析统计失败"}), 500


