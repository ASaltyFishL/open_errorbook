"""
管理员专用接口：查看/管理指定用户的错题、API 配置、学习记录
所有接口需要admin_required（role='admin' 的JWT）
"""
from flask import Blueprint, jsonify, request
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.controllers.auth_controller import admin_required
from app.database import (
    get_db, User, Mistake, MistakeTag, Tag,
    ApiConfig, LearningRecord, PracticeSession
)
from app.services.mistake_service import MistakeService
from app.services.tag_service import TagService
from app.services.config_service import ConfigService

admin_bp = Blueprint("admin", __name__)


@admin_bp.route("/api/admin/mistakes", methods=["GET"])
@admin_required
def get_admin_mistake_overview():
    """管理员全局查看错题分布"""
    try:
        db: Session = get_db()
        keyword = request.args.get("keyword", "").strip()
        page = int(request.args.get("page", 1))
        page_size = int(request.args.get("page_size", 20))

        query = db.query(Mistake).join(User, User.id == Mistake.user_id).filter(Mistake.is_deleted == False)
        if keyword:
            like_keyword = f"%{keyword}%"
            query = query.filter(
                (Mistake.question.like(like_keyword)) |
                (User.username.like(like_keyword)) |
                (User.nickname.like(like_keyword))
            )

        total = query.count()
        items = query.order_by(Mistake.created_at.desc()) \
            .offset((page - 1) * page_size).limit(page_size).all()

        return jsonify({
            "success": True,
            "items": [{
                "id": item.id,
                "question": item.question[:120] + ("..." if len(item.question) > 120 else ""),
                "difficulty": item.difficulty,
                "question_type": item.question_type,
                "username": item.user.username if item.user else "—",
                "nickname": item.user.nickname if item.user else None,
                "created_at": item.created_at.isoformat() if item.created_at else None,
                "tags": [rel.tag.name for rel in item.tags if rel.tag]
            } for item in items],
            "total": total,
            "page": page,
            "page_size": page_size
        }), 200
    except Exception:
        import traceback; traceback.print_exc()
        return jsonify({"success": False, "error": "获取全局错题失败"}), 500


@admin_bp.route("/api/admin/mistakes/<int:mistake_id>", methods=["GET"])
@admin_required
def get_admin_mistake_detail(mistake_id):
    try:
        db: Session = get_db()
        mistake = db.query(Mistake).filter(Mistake.id == mistake_id, Mistake.is_deleted == False).first()
        if not mistake:
            return jsonify({"success": False, "error": "错题不存在"}), 404

        return jsonify({
            "success": True,
            "mistake": {
                "id": mistake.id,
                "user_id": mistake.user_id,
                "question": mistake.question,
                "correct_answer": mistake.correct_answer,
                "user_wrong_answer": mistake.user_wrong_answer,
                "analysis": mistake.analysis,
                "question_type": mistake.question_type,
                "difficulty": mistake.difficulty,
                "source": mistake.source,
                "tags": [rel.tag.name for rel in mistake.tags if rel.tag]
            }
        }), 200
    except Exception:
        import traceback; traceback.print_exc()
        return jsonify({"success": False, "error": "获取错题详情失败"}), 500


@admin_bp.route("/api/admin/mistakes/<int:mistake_id>", methods=["PUT"])
@admin_required
def update_admin_mistake(mistake_id):
    try:
        db: Session = get_db()
        mistake = db.query(Mistake).filter(Mistake.id == mistake_id, Mistake.is_deleted == False).first()
        if not mistake:
            return jsonify({"success": False, "error": "错题不存在"}), 404

        data = request.json or {}
        mistake_service = MistakeService(db)
        if "is_archived" in data:
            archived = bool(data.get("is_archived"))
            updated = (
                mistake_service.archive_mistake(mistake_id, mistake.user_id)
                if archived
                else mistake_service.unarchive_mistake(mistake_id, mistake.user_id)
            )
            return jsonify({
                "success": True,
                "message": "错题归档状态更新成功",
                "mistake": {"id": updated.id, "is_archived": updated.is_archived}
            }), 200

        updated = mistake_service.update_mistake(
            mistake_id=mistake_id,
            user_id=mistake.user_id,
            question=data.get("question"),
            correct_answer=data.get("correct_answer"),
            analysis=data.get("analysis"),
            options=data.get("options"),
            user_wrong_answer=data.get("user_wrong_answer"),
            question_type=data.get("question_type"),
            difficulty=data.get("difficulty"),
            tags=data.get("tags"),
            image_path=data.get("image_path"),
        )
        return jsonify({"success": True, "message": "错题更新成功", "mistake": {"id": updated.id}}), 200
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception:
        import traceback; traceback.print_exc()
        return jsonify({"success": False, "error": "更新错题失败"}), 500


@admin_bp.route("/api/admin/mistakes/<int:mistake_id>", methods=["DELETE"])
@admin_required
def delete_admin_mistake(mistake_id):
    try:
        db: Session = get_db()
        mistake = db.query(Mistake).filter(Mistake.id == mistake_id, Mistake.is_deleted == False).first()
        if not mistake:
            return jsonify({"success": False, "error": "错题不存在"}), 404

        mistake_service = MistakeService(db)
        mistake_service.delete_mistake(mistake_id, mistake.user_id)
        return jsonify({"success": True, "message": "错题删除成功"}), 200
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception:
        import traceback; traceback.print_exc()
        return jsonify({"success": False, "error": "删除错题失败"}), 500


@admin_bp.route("/api/admin/tags", methods=["GET"])
@admin_required
def get_admin_tag_overview():
    """管理员全局查看标签"""
    try:
        db: Session = get_db()
        type = request.args.get("type")
        keyword = (request.args.get("keyword") or "").strip()
        page = max(int(request.args.get("page", 1)), 1)
        page_size = max(int(request.args.get("page_size", 10)), 1)

        query = db.query(Tag)
        if type:
            query = query.filter(Tag.type == type)
        if keyword:
            like_kw = f"%{keyword}%"
            query = query.outerjoin(User, User.id == Tag.user_id).filter(
                or_(
                    Tag.name.like(like_kw),
                    User.username.like(like_kw),
                    User.nickname.like(like_kw)
                )
            )

        total = query.count()
        tags = query.order_by(Tag.id.asc()).offset((page - 1) * page_size).limit(page_size).all()
        tag_service = TagService(db)

        results = []
        for tag in tags:
            usage_count = db.query(MistakeTag).join(Mistake, Mistake.id == MistakeTag.mistake_id).filter(
                MistakeTag.tag_id == tag.id,
                Mistake.is_deleted == False
            ).count()
            results.append({
                **tag_service._tag_to_dict(tag),
                "owner_name": tag.user.username if tag.user else "系统预设",
                "usage_count": usage_count,
            })

        return jsonify({
            "success": True,
            "items": results,
            "total": total,
            "page": page,
            "page_size": page_size,
        }), 200
    except Exception:
        import traceback; traceback.print_exc()
        return jsonify({"success": False, "error": "获取全局标签失败"}), 500


@admin_bp.route("/api/admin/tags/parents", methods=["GET"])
@admin_required
def get_admin_tag_parents():
    try:
        db: Session = get_db()
        type = request.args.get("type")
        tag_service = TagService(db)
        parents = tag_service.get_parent_tags(type=type)
        return jsonify({
            "success": True,
            "tags": [{"id": tag.id, "name": tag.name, "type": tag.type} for tag in parents]
        }), 200
    except Exception:
        import traceback; traceback.print_exc()
        return jsonify({"success": False, "error": "获取父标签失败"}), 500


@admin_bp.route("/api/admin/tags", methods=["POST"])
@admin_required
def create_admin_tag():
    try:
        db: Session = get_db()
        data = request.json or {}
        tag_service = TagService(db)
        tag = tag_service.create_tag(
            name=data.get("name"),
            type=data.get("type", "custom"),
            parent_id=data.get("parent_id"),
            user_id=None if data.get("is_system", True) else data.get("user_id")
        )
        return jsonify({"success": True, "tag": tag_service._tag_to_dict(tag)}), 201
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception:
        import traceback; traceback.print_exc()
        return jsonify({"success": False, "error": "创建标签失败"}), 500


@admin_bp.route("/api/admin/tags/<int:tag_id>", methods=["PUT"])
@admin_required
def update_admin_tag(tag_id):
    try:
        db: Session = get_db()
        data = request.json or {}
        tag_service = TagService(db)
        tag = tag_service.update_tag(
            tag_id=tag_id,
            name=data.get("name"),
            type=data.get("type"),
            parent_id=data.get("parent_id", 'UNSET'),
            user_id=None,
        )
        return jsonify({"success": True, "tag": tag_service._tag_to_dict(tag)}), 200
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception:
        import traceback; traceback.print_exc()
        return jsonify({"success": False, "error": "更新标签失败"}), 500


@admin_bp.route("/api/admin/tags/<int:tag_id>", methods=["DELETE"])
@admin_required
def delete_admin_tag(tag_id):
    try:
        db: Session = get_db()
        tag_service = TagService(db)
        tag_service.delete_tag(tag_id, user_id=None)
        return jsonify({"success": True, "message": "标签删除成功"}), 200
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception:
        import traceback; traceback.print_exc()
        return jsonify({"success": False, "error": "删除标签失败"}), 500


@admin_bp.route("/api/admin/settings/overview", methods=["GET"])
@admin_required
def get_admin_settings_overview():
    """管理员系统设置总览"""
    try:
        db: Session = get_db()

        provider_stats = db.query(
            ApiConfig.provider_type,
            ApiConfig.provider,
        ).all()

        api_total = db.query(ApiConfig).count()
        api_active = db.query(ApiConfig).filter(ApiConfig.is_active == True).count()
        user_total = db.query(User).count()
        tag_total = db.query(Tag).count()
        system_tag_total = db.query(Tag).filter(Tag.user_id == None).count()

        return jsonify({
            "success": True,
            "stats": {
                "api_total": api_total,
                "api_active": api_active,
                "user_total": user_total,
                "tag_total": tag_total,
                "system_tag_total": system_tag_total,
            },
            "providers": [{
                "provider_type": provider_type,
                "provider": provider,
            } for provider_type, provider in provider_stats]
        }), 200
    except Exception:
        import traceback; traceback.print_exc()
        return jsonify({"success": False, "error": "获取系统设置总览失败"}), 500


@admin_bp.route("/api/admin/settings/recommendation/weights", methods=["GET"])
@admin_required
def get_admin_recommendation_weights():
    try:
        db: Session = get_db()
        config_service = ConfigService(db)
        weights = config_service.get_recommendation_weights(user_id=None)
        return jsonify({"success": True, "weights": weights}), 200
    except Exception:
        import traceback; traceback.print_exc()
        return jsonify({"success": False, "error": "获取推荐权重失败"}), 500


@admin_bp.route("/api/admin/settings/recommendation/weights", methods=["POST"])
@admin_required
def save_admin_recommendation_weights():
    try:
        db: Session = get_db()
        data = request.json or {}
        weights = data.get("weights") or {}
        config_service = ConfigService(db)
        for key, value in weights.items():
            config_service.set_config(f"recommendation.{key}", str(value), "管理员设置的全局推荐权重")
        return jsonify({"success": True, "message": "推荐权重已保存"}), 200
    except Exception:
        import traceback; traceback.print_exc()
        return jsonify({"success": False, "error": "保存推荐权重失败"}), 500


@admin_bp.route("/api/admin/settings/configs", methods=["GET"])
@admin_required
def get_admin_system_configs():
    try:
        db: Session = get_db()
        config_service = ConfigService(db)
        configs = config_service.get_all_configs()
        return jsonify({
            "success": True,
            "items": [{"config_key": k, "config_value": v} for k, v in configs.items()]
        }), 200
    except Exception:
        import traceback; traceback.print_exc()
        return jsonify({"success": False, "error": "获取系统配置失败"}), 500


@admin_bp.route("/api/admin/settings/configs", methods=["POST"])
@admin_required
def save_admin_system_config():
    try:
        db: Session = get_db()
        data = request.json or {}
        key = (data.get("config_key") or "").strip()
        if not key:
            return jsonify({"success": False, "error": "配置键不能为空"}), 400
        config_service = ConfigService(db)
        config = config_service.set_config(key, data.get("config_value", ""), data.get("description"))
        return jsonify({
            "success": True,
            "item": {"config_key": config.config_key, "config_value": config.config_value, "description": config.description}
        }), 200
    except Exception:
        import traceback; traceback.print_exc()
        return jsonify({"success": False, "error": "保存系统配置失败"}), 500


@admin_bp.route("/api/admin/settings/configs/<path:config_key>", methods=["DELETE"])
@admin_required
def delete_admin_system_config(config_key):
    try:
        db: Session = get_db()
        config_service = ConfigService(db)
        success = config_service.delete_config(config_key)
        if not success:
            return jsonify({"success": False, "error": "配置不存在"}), 404
        return jsonify({"success": True, "message": "系统配置删除成功"}), 200
    except Exception:
        import traceback; traceback.print_exc()
        return jsonify({"success": False, "error": "删除系统配置失败"}), 500


@admin_bp.route("/api/admin/settings/api/provider-fields", methods=["GET"])
@admin_required
def get_admin_api_provider_fields():
    try:
        db: Session = get_db()
        config_service = ConfigService(db)
        return jsonify({"success": True, "provider_fields": config_service.get_provider_fields()}), 200
    except Exception:
        import traceback; traceback.print_exc()
        return jsonify({"success": False, "error": "获取提供商字段失败"}), 500


@admin_bp.route("/api/admin/settings/api-configs", methods=["GET"])
@admin_required
def get_admin_all_user_api_configs():
    try:
        db: Session = get_db()
        keyword = (request.args.get("keyword") or "").strip()
        provider_type = request.args.get("provider_type")

        query = db.query(ApiConfig, User).join(User, User.id == ApiConfig.user_id)
        if keyword:
            like_kw = f"%{keyword}%"
            query = query.filter(
                or_(User.username.like(like_kw), User.nickname.like(like_kw), User.email.like(like_kw))
            )
        if provider_type:
            query = query.filter(ApiConfig.provider_type == provider_type)

        rows = query.order_by(ApiConfig.created_at.desc()).all()
        config_service = ConfigService(db)
        items = []
        for cfg, user in rows:
            item = config_service._serialize_api_config(cfg)
            item.update({
                "user_id": user.id,
                "username": user.username,
                "nickname": user.nickname,
                "email": user.email,
                "raw_config_data": cfg.config_data or {},
            })
            items.append(item)

        return jsonify({"success": True, "items": items}), 200
    except Exception:
        import traceback; traceback.print_exc()
        return jsonify({"success": False, "error": "获取用户API配置失败"}), 500


# =====================================================
# 用户详情：基本信息 + 汇总统计
# =====================================================

@admin_bp.route("/api/admin/users/<int:user_id>/details", methods=["GET"])
@admin_required
def get_user_details(user_id):
    """获取指定用户的基本信息和汇总统计"""
    try:
        db: Session = get_db()

        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return jsonify({"success": False, "error": "用户不存在"}), 404

        total_mistakes = db.query(Mistake).filter(
            Mistake.user_id == user_id,
            Mistake.is_deleted == False
        ).count()
        total_records = db.query(LearningRecord).filter(LearningRecord.user_id == user_id).count()
        correct_records = db.query(LearningRecord).filter(
            LearningRecord.user_id == user_id, LearningRecord.is_correct == True
        ).count()
        total_api_configs = db.query(ApiConfig).filter(ApiConfig.user_id == user_id).count()

        return jsonify({
            "success": True,
            "user": {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "nickname": user.nickname,
                "grade": user.grade,
                "role": user.role,
                "is_active": user.is_active,
                "created_at": user.created_at.isoformat() if user.created_at else None
            },
            "stats": {
                "total_mistakes": total_mistakes,
                "total_records": total_records,
                "correct_records": correct_records,
                "accuracy_rate": round(correct_records / total_records * 100, 1) if total_records > 0 else 0,
                "total_api_configs": total_api_configs
            }
        }), 200
    except Exception as e:
        import traceback; traceback.print_exc()
        return jsonify({"success": False, "error": "获取用户详情失败"}), 500


# =====================================================
# 用户错题列表（分页）
# =====================================================

@admin_bp.route("/api/admin/users/<int:user_id>/mistakes", methods=["GET"])
@admin_required
def get_user_mistakes(user_id):
    """获取指定用户的错题列表"""
    try:
        db: Session = get_db()

        if not db.query(User).filter(User.id == user_id).first():
            return jsonify({"success": False, "error": "用户不存在"}), 404

        page = int(request.args.get("page", 1))
        page_size = int(request.args.get("page_size", 20))
        keyword = request.args.get("keyword", "").strip() or None
        question_type = request.args.get("question_type") or None
        difficulty = request.args.get("difficulty", type=int)
        tag_name = request.args.get("tag_name") or None
        is_archived = request.args.get("is_archived", "false").lower() == "true"

        mistake_service = MistakeService(db)
        result = mistake_service.get_mistakes_by_user(
            user_id=user_id,
            question_type=question_type,
            difficulty=difficulty,
            keyword=keyword,
            tag_name=tag_name,
            is_archived=is_archived,
            page=page,
            page_size=page_size,
        )

        mistakes = result["items"]
        total = result["total"]

        results = []
        for m in mistakes:
            tags = [mt.tag.name for mt in m.tags if mt.tag]
            results.append({
                "id": m.id,
                "question": m.question[:100] + ("..." if len(m.question) > 100 else ""),
                "question_type": m.question_type,
                "difficulty": m.difficulty,
                "is_archived": m.is_archived,
                "source": m.source,
                "tags": tags,
                "created_at": m.created_at.isoformat() if m.created_at else None
            })

        return jsonify({
            "success": True,
            "mistakes": results,
            "total": total,
            "page": page,
            "page_size": page_size
        }), 200
    except Exception as e:
        import traceback; traceback.print_exc()
        return jsonify({"success": False, "error": "获取错题列表失败"}), 500


@admin_bp.route("/api/admin/users/<int:user_id>/mistakes", methods=["POST"])
@admin_required
def create_user_mistake(user_id):
    """管理员为指定用户创建错题"""
    try:
        db: Session = get_db()
        if not db.query(User).filter(User.id == user_id).first():
            return jsonify({"success": False, "error": "用户不存在"}), 404

        data = request.json or {}
        question = data.get("question")
        correct_answer = data.get("correct_answer") or data.get("answer")
        if not question or not correct_answer:
            return jsonify({"success": False, "error": "题目和答案不能为空"}), 400

        mistake_service = MistakeService(db)
        mistake = mistake_service.create_mistake(
            user_id=user_id,
            question=question,
            correct_answer=correct_answer,
            analysis=data.get("analysis"),
            options=data.get("options"),
            user_wrong_answer=data.get("user_wrong_answer"),
            question_type=data.get("question_type", "other"),
            difficulty=data.get("difficulty", 3),
            source=data.get("source", "admin"),
            image_path=data.get("image_path"),
            tags=data.get("tags", []),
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
                "question_type": mistake.question_type,
                "difficulty": mistake.difficulty,
                "source": mistake.source,
                "image_path": mistake.image_path,
                "is_archived": mistake.is_archived,
                "created_at": mistake.created_at.isoformat() if mistake.created_at else None,
                "tags": [tag.tag.name for tag in mistake.tags if tag.tag]
            }
        }), 201
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception:
        import traceback; traceback.print_exc()
        return jsonify({"success": False, "error": "创建错题失败"}), 500


@admin_bp.route("/api/admin/users/<int:user_id>/mistakes/<int:mistake_id>", methods=["GET"])
@admin_required
def get_user_mistake_detail(user_id, mistake_id):
    """管理员获取指定用户错题详情"""
    try:
        db: Session = get_db()
        if not db.query(User).filter(User.id == user_id).first():
            return jsonify({"success": False, "error": "用户不存在"}), 404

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
                "question_type": mistake.question_type,
                "difficulty": mistake.difficulty,
                "source": mistake.source,
                "image_path": mistake.image_path,
                "is_archived": mistake.is_archived,
                "created_at": mistake.created_at.isoformat() if mistake.created_at else None,
                "updated_at": mistake.updated_at.isoformat() if mistake.updated_at else None,
                "tags": [tag.tag.name for tag in mistake.tags if tag.tag]
            }
        }), 200
    except Exception:
        import traceback; traceback.print_exc()
        return jsonify({"success": False, "error": "获取错题详情失败"}), 500


@admin_bp.route("/api/admin/users/<int:user_id>/mistakes/<int:mistake_id>", methods=["PUT"])
@admin_required
def update_user_mistake(user_id, mistake_id):
    """管理员更新指定用户错题"""
    try:
        db: Session = get_db()
        if not db.query(User).filter(User.id == user_id).first():
            return jsonify({"success": False, "error": "用户不存在"}), 404

        data = request.json or {}
        mistake_service = MistakeService(db)
        mistake = mistake_service.update_mistake(
            mistake_id=mistake_id,
            user_id=user_id,
            question=data.get("question"),
            correct_answer=data.get("correct_answer") or data.get("answer"),
            analysis=data.get("analysis"),
            options=data.get("options"),
            user_wrong_answer=data.get("user_wrong_answer"),
            question_type=data.get("question_type"),
            difficulty=data.get("difficulty"),
            tags=data.get("tags"),
            image_path=data.get("image_path"),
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
                "question_type": mistake.question_type,
                "difficulty": mistake.difficulty,
                "source": mistake.source,
                "image_path": mistake.image_path,
                "is_archived": mistake.is_archived,
                "tags": [tag.tag.name for tag in mistake.tags if tag.tag]
            }
        }), 200
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception:
        import traceback; traceback.print_exc()
        return jsonify({"success": False, "error": "更新错题失败"}), 500


@admin_bp.route("/api/admin/users/<int:user_id>/mistakes/<int:mistake_id>", methods=["DELETE"])
@admin_required
def delete_user_mistake(user_id, mistake_id):
    """管理员删除指定用户错题"""
    try:
        db: Session = get_db()
        if not db.query(User).filter(User.id == user_id).first():
            return jsonify({"success": False, "error": "用户不存在"}), 404

        mistake_service = MistakeService(db)
        mistake_service.delete_mistake(mistake_id, user_id)
        return jsonify({"success": True, "message": "错题删除成功"}), 200
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception:
        import traceback; traceback.print_exc()
        return jsonify({"success": False, "error": "删除错题失败"}), 500


@admin_bp.route("/api/admin/users/<int:user_id>/tags", methods=["GET"])
@admin_required
def get_user_tags(user_id):
    """管理员获取指定用户标签列表"""
    try:
        db: Session = get_db()
        if not db.query(User).filter(User.id == user_id).first():
            return jsonify({"success": False, "error": "用户不存在"}), 404

        type = request.args.get("type")
        tag_service = TagService(db)
        tags = tag_service.get_tags(type=type, user_id=user_id)
        return jsonify({
            "success": True,
            "tags": [tag_service._tag_to_dict(t) for t in tags]
        }), 200
    except Exception:
        import traceback; traceback.print_exc()
        return jsonify({"success": False, "error": "获取标签列表失败"}), 500


@admin_bp.route("/api/admin/users/<int:user_id>/tags/tree", methods=["GET"])
@admin_required
def get_user_tag_tree(user_id):
    """管理员获取指定用户标签树"""
    try:
        db: Session = get_db()
        if not db.query(User).filter(User.id == user_id).first():
            return jsonify({"success": False, "error": "用户不存在"}), 404

        type = request.args.get("type")
        tag_service = TagService(db)
        tree = tag_service.get_tag_tree(type=type, user_id=user_id)
        return jsonify({"success": True, "tree": tree}), 200
    except Exception:
        import traceback; traceback.print_exc()
        return jsonify({"success": False, "error": "获取标签树失败"}), 500


@admin_bp.route("/api/admin/users/<int:user_id>/tags/parents", methods=["GET"])
@admin_required
def get_user_parent_tags(user_id):
    """管理员获取指定用户可选父标签"""
    try:
        db: Session = get_db()
        if not db.query(User).filter(User.id == user_id).first():
            return jsonify({"success": False, "error": "用户不存在"}), 404

        type = request.args.get("type")
        tag_service = TagService(db)
        parents = tag_service.get_parent_tags(type=type, user_id=user_id)
        return jsonify({
            "success": True,
            "tags": [{"id": t.id, "name": t.name, "type": t.type} for t in parents]
        }), 200
    except Exception:
        import traceback; traceback.print_exc()
        return jsonify({"success": False, "error": "获取父标签失败"}), 500


@admin_bp.route("/api/admin/users/<int:user_id>/tags", methods=["POST"])
@admin_required
def create_user_tag(user_id):
    """管理员为指定用户创建标签"""
    try:
        db: Session = get_db()
        if not db.query(User).filter(User.id == user_id).first():
            return jsonify({"success": False, "error": "用户不存在"}), 404

        data = request.json or {}
        if not data.get("name"):
            return jsonify({"success": False, "error": "标签名称不能为空"}), 400

        tag_service = TagService(db)
        tag = tag_service.create_tag(
            name=data.get("name"),
            type=data.get("type", "custom"),
            parent_id=data.get("parent_id"),
            user_id=user_id,
        )
        return jsonify({
            "success": True,
            "message": "标签创建成功",
            "tag": tag_service._tag_to_dict(tag)
        }), 201
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception:
        import traceback; traceback.print_exc()
        return jsonify({"success": False, "error": "创建标签失败"}), 500


@admin_bp.route("/api/admin/users/<int:user_id>/tags/<int:tag_id>", methods=["PUT"])
@admin_required
def update_user_tag(user_id, tag_id):
    """管理员更新指定用户标签"""
    try:
        db: Session = get_db()
        if not db.query(User).filter(User.id == user_id).first():
            return jsonify({"success": False, "error": "用户不存在"}), 404

        data = request.json or {}
        tag_service = TagService(db)
        tag = tag_service.update_tag(
            tag_id=tag_id,
            name=data.get("name"),
            type=data.get("type"),
            parent_id=data.get("parent_id", 'UNSET'),
            user_id=user_id,
        )
        return jsonify({
            "success": True,
            "message": "标签更新成功",
            "tag": tag_service._tag_to_dict(tag)
        }), 200
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception:
        import traceback; traceback.print_exc()
        return jsonify({"success": False, "error": "更新标签失败"}), 500


@admin_bp.route("/api/admin/users/<int:user_id>/tags/<int:tag_id>", methods=["DELETE"])
@admin_required
def delete_user_tag(user_id, tag_id):
    """管理员删除指定用户标签"""
    try:
        db: Session = get_db()
        if not db.query(User).filter(User.id == user_id).first():
            return jsonify({"success": False, "error": "用户不存在"}), 404

        tag_service = TagService(db)
        tag_service.delete_tag(tag_id, user_id=user_id)
        return jsonify({"success": True, "message": "标签删除成功"}), 200
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception:
        import traceback; traceback.print_exc()
        return jsonify({"success": False, "error": "删除标签失败"}), 500


# =====================================================
# 用户 API 配置列表
# =====================================================

@admin_bp.route("/api/admin/users/<int:user_id>/api-configs", methods=["GET"])
@admin_required
def get_user_api_configs(user_id):
    """获取指定用户的API 配置列表（隐藏密钥核心内容）"""
    try:

        db: Session = get_db()

        if not db.query(User).filter(User.id == user_id).first():
            return jsonify({"success": False, "error": "用户不存在"}), 404

        configs = db.query(ApiConfig).filter(ApiConfig.user_id == user_id)\
            .order_by(ApiConfig.created_at.desc()).all()

        results = []
        for c in configs:
            # 对密钥进行脱敏处理
            safe_data = {}
            for k, v in (c.config_data or {}).items():
                if isinstance(v, str) and len(v) > 6:
                    safe_data[k] = v[:3] + "***" + v[-3:]
                else:
                    safe_data[k] = v
            results.append({
                "id": c.id,
                "config_name": c.config_name,
                "provider_type": c.provider_type,
                "provider": c.provider,
                "is_active": c.is_active,
                "is_valid": c.is_valid,
                "config_data": safe_data,
                "last_tested_at": c.last_tested_at.isoformat() if c.last_tested_at else None,
                "created_at": c.created_at.isoformat() if c.created_at else None
            })

        return jsonify({"success": True, "api_configs": results}), 200
    except Exception as e:
        import traceback; traceback.print_exc()
        return jsonify({"success": False, "error": "获取 API 配置失败"}), 500


@admin_bp.route("/api/admin/users/<int:user_id>/api-configs", methods=["POST"])
@admin_required
def create_admin_user_api_config(user_id):
    try:
        db: Session = get_db()
        if not db.query(User).filter(User.id == user_id).first():
            return jsonify({"success": False, "error": "用户不存在"}), 404
        config_service = ConfigService(db)
        config = config_service.create_api_config(user_id, request.json or {})
        return jsonify({"success": True, "config": config, "message": "API配置创建成功"}), 201
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception:
        import traceback; traceback.print_exc()
        return jsonify({"success": False, "error": "创建 API 配置失败"}), 500


@admin_bp.route("/api/admin/users/<int:user_id>/api-configs/<int:config_id>", methods=["PUT"])
@admin_required
def update_admin_user_api_config(user_id, config_id):
    try:
        db: Session = get_db()
        if not db.query(User).filter(User.id == user_id).first():
            return jsonify({"success": False, "error": "用户不存在"}), 404
        config_service = ConfigService(db)
        config = config_service.update_api_config(user_id, config_id, request.json or {})
        return jsonify({"success": True, "config": config, "message": "API配置更新成功"}), 200
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception:
        import traceback; traceback.print_exc()
        return jsonify({"success": False, "error": "更新 API 配置失败"}), 500


@admin_bp.route("/api/admin/users/<int:user_id>/api-configs/<int:config_id>", methods=["DELETE"])
@admin_required
def delete_admin_user_api_config(user_id, config_id):
    try:
        db: Session = get_db()
        if not db.query(User).filter(User.id == user_id).first():
            return jsonify({"success": False, "error": "用户不存在"}), 404
        config_service = ConfigService(db)
        config_service.delete_api_config(user_id, config_id)
        return jsonify({"success": True, "message": "API配置删除成功"}), 200
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception:
        import traceback; traceback.print_exc()
        return jsonify({"success": False, "error": "删除 API 配置失败"}), 500


@admin_bp.route("/api/admin/users/<int:user_id>/api-configs/<int:config_id>/activate", methods=["POST"])
@admin_required
def activate_admin_user_api_config(user_id, config_id):
    try:
        db: Session = get_db()
        config_service = ConfigService(db)
        config = config_service.activate_api_config(user_id, config_id)
        return jsonify({"success": True, "config": config, "message": "已启用该配置"}), 200
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception:
        import traceback; traceback.print_exc()
        return jsonify({"success": False, "error": "启用 API 配置失败"}), 500


@admin_bp.route("/api/admin/users/<int:user_id>/api-configs/<int:config_id>/deactivate", methods=["POST"])
@admin_required
def deactivate_admin_user_api_config(user_id, config_id):
    try:
        db: Session = get_db()
        config_service = ConfigService(db)
        config = config_service.deactivate_api_config(user_id, config_id)
        return jsonify({"success": True, "config": config, "message": "已停用该配置"}), 200
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception:
        import traceback; traceback.print_exc()
        return jsonify({"success": False, "error": "停用 API 配置失败"}), 500


@admin_bp.route("/api/admin/users/<int:user_id>/api-configs/toggle-service", methods=["POST"])
@admin_required
def toggle_admin_user_api_service(user_id):
    try:
        db: Session = get_db()
        data = request.json or {}
        provider_type = data.get("provider_type")
        enabled = data.get("enabled", True)
        config_service = ConfigService(db)
        config_service.toggle_service_type(user_id, provider_type, enabled)
        return jsonify({"success": True, "message": "服务状态已更新"}), 200
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception:
        import traceback; traceback.print_exc()
        return jsonify({"success": False, "error": "切换服务状态失败"}), 500


# =====================================================
# 用户学习记录（分页）
# =====================================================

@admin_bp.route("/api/admin/users/<int:user_id>/learning", methods=["GET"])
@admin_required
def get_user_learning(user_id):
    """获取指定用户的学习记录"""
    try:
        db: Session = get_db()

        if not db.query(User).filter(User.id == user_id).first():
            return jsonify({"success": False, "error": "用户不存在"}), 404

        page = int(request.args.get("page", 1))
        page_size = int(request.args.get("page_size", 20))

        total = db.query(LearningRecord).filter(LearningRecord.user_id == user_id).count()
        records = db.query(LearningRecord).filter(LearningRecord.user_id == user_id)\
            .order_by(LearningRecord.attempt_date.desc())\
            .offset((page - 1) * page_size).limit(page_size).all()

        results = []
        for r in records:
            results.append({
                "id": r.id,
                "mistake_id": r.mistake_id,
                "question_preview": (r.mistake.question[:80] + "...") if r.mistake and len(r.mistake.question) > 80
                                    else (r.mistake.question if r.mistake else ""),
                "is_correct": r.is_correct,
                "score": r.score,
                "time_spent": r.time_spent,
                "attempt_date": r.attempt_date.isoformat() if r.attempt_date else None
            })

        return jsonify({
            "success": True,
            "records": results,
            "total": total,
            "page": page,
            "page_size": page_size
        }), 200
    except Exception as e:
        import traceback; traceback.print_exc()
        return jsonify({"success": False, "error": "获取学习记录失败"}), 500
