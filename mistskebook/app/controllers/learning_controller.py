import traceback

from flask import Blueprint, jsonify, request, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy.orm import Session
from datetime import datetime, timedelta

from app.database import get_db, PracticeSession, utcnow
from app.services.learning_service import LearningService

learning_bp = Blueprint("learning", __name__)

@learning_bp.route("/api/learning/record", methods=["POST"])
@jwt_required()
def record_learning_activity():
    """记录学习活动"""
    try:
        user_id = int(get_jwt_identity())
        data = request.json
        
        if not data:
            return jsonify({"success": False, "error": "缺少请求数据"}), 400
        
        mistake_id = data.get("mistake_id")
        is_correct = data.get("is_correct", False)
        answer = data.get("answer")
        time_spent = data.get("time_spent")
        
        if not mistake_id:
            return jsonify({"success": False, "error": "错题ID不能为空"}), 400
        
        db: Session = get_db()
        learning_service = LearningService(db)
        
        record = learning_service.record_learning_activity(
            user_id=user_id,
            mistake_id=mistake_id,
            is_correct=is_correct,
            answer=answer,
            time_spent=time_spent,
            session_id=data.get("session_id")
        )
        
        return jsonify({
            "success": True,
            "message": "学习活动记录成功",
            "record": {
                "id": record.id,
                "mistake_id": record.mistake_id,
                "is_correct": record.is_correct,
                "attempt_date": record.attempt_date.isoformat()
            }
        }), 201
        
    except Exception as e:
        traceback.print_exc()
        current_app.logger.error(f"记录学习活动失败: {e}")
        return jsonify({"success": False, "error": "记录学习活动失败"}), 500

@learning_bp.route("/api/learning/progress", methods=["GET"])
@jwt_required()
def get_learning_progress():
    """获取学习进度"""
    try:
        user_id = int(get_jwt_identity())
        tag_id = request.args.get("tag_id", type=int)
        
        db: Session = get_db()
        learning_service = LearningService(db)
        
        if tag_id:
            progress = learning_service.get_learning_progress(user_id, tag_id)
            if not progress:
                return jsonify({"success": False, "error": "学习进度不存在"}), 404
            
            return jsonify({
                "success": True,
                "progress": {
                    "tag_id": progress.tag_id,
                    "mastery_level": progress.mastery_level,
                    "mastery_score": progress.mastery_score,
                    "review_count": progress.review_count,
                    "last_reviewed_at": progress.last_reviewed_at.isoformat() if progress.last_reviewed_at else None
                }
            }), 200
        else:
            progress_list = learning_service.get_learning_progress(user_id)
            return jsonify({
                "success": True,
                "progress_list": [{
                    "tag_id": p.tag_id,
                    "mastery_level": p.mastery_level,
                    "mastery_score": p.mastery_score,
                    "review_count": p.review_count
                } for p in progress_list]
            }), 200
        
    except Exception as e:
        traceback.print_exc()
        current_app.logger.error(f"获取学习进度失败: {e}")
        return jsonify({"success": False, "error": "获取学习进度失败"}), 500

@learning_bp.route("/api/learning/records", methods=["GET"])
@jwt_required()
def get_learning_records():
    """获取学习记录"""
    try:
        user_id = int(get_jwt_identity())
        mistake_id = request.args.get("mistake_id", type=int)
        days = request.args.get("days", 7, type=int)
        page = request.args.get("page", 1, type=int)
        page_size = request.args.get("page_size", 20, type=int)
        
        end_date = utcnow()
        start_date = end_date - timedelta(days=days)
        
        db: Session = get_db()
        learning_service = LearningService(db)
        
        records = learning_service.get_learning_records(
            user_id=user_id,
            mistake_id=mistake_id,
            start_date=start_date,
            end_date=end_date,
            page=page,
            page_size=page_size
        )
        
        return jsonify({
            "success": True,
            "records": [{
                "id": r.id,
                "mistake_id": r.mistake_id,
                "is_correct": r.is_correct,
                "answer": r.user_answer,
                "time_spent": r.time_spent,
                "attempt_date": r.attempt_date.isoformat()
            } for r in records]
        }), 200
        
    except Exception as e:
        traceback.print_exc()
        current_app.logger.error(f"获取学习记录失败: {e}")
        return jsonify({"success": False, "error": "获取学习记录失败"}), 500

@learning_bp.route("/api/learning/statistics", methods=["GET"])
@jwt_required()
def get_learning_statistics():
    """获取学习统计信息"""
    try:
        user_id = int(get_jwt_identity())
        days = request.args.get("days", 7, type=int)
        
        db: Session = get_db()
        learning_service = LearningService(db)
        
        stats = learning_service.get_learning_statistics(user_id, days)
        
        return jsonify({"success": True, "statistics": stats}), 200
        
    except Exception as e:
        traceback.print_exc()
        current_app.logger.error(f"获取学习统计失败: {e}")
        return jsonify({"success": False, "error": "获取学习统计失败"}), 500

@learning_bp.route("/api/learning/schedule", methods=["GET"])
@jwt_required()
def get_review_schedule():
    """获取复习计划"""
    try:
        user_id = int(get_jwt_identity())
        days_ahead = request.args.get("days_ahead", 7, type=int)
        
        db: Session = get_db()
        learning_service = LearningService(db)
        
        schedule = learning_service.get_review_schedule(user_id, days_ahead)
        
        return jsonify({"success": True, "schedule": schedule}), 200
        
    except Exception as e:
        traceback.print_exc()
        current_app.logger.error(f"获取复习计划失败: {e}")
        return jsonify({"success": False, "error": "获取复习计划失败"}), 500


@learning_bp.route("/api/learning/activities", methods=["GET"])
@jwt_required()
def get_recent_activities():
    """获取最近学习活动"""
    try:
        user_id = int(get_jwt_identity())
        limit = request.args.get("limit", 10, type=int)

        db: Session = get_db()
        learning_service = LearningService(db)

        activities = learning_service.get_recent_activities(user_id, limit)

        return jsonify({"success": True, "activities": activities}), 200

    except Exception as e:
        traceback.print_exc()
        current_app.logger.error(f"获取最近活动失败 {e}")
        return jsonify({"success": False, "error": "获取最近活动失败"}), 500


# =====================================================
# 练习场次（PracticeSession）接口
# =====================================================

@learning_bp.route("/api/learning/sessions", methods=["POST"])
@jwt_required()
def create_practice_session():
    """创建练习场次"""
    try:
        user_id = int(get_jwt_identity())
        data = request.json or {}

        title = data.get("title")
        practice_type = data.get("practice_type", "custom")
        total_count = data.get("total_count", 0)

        if practice_type not in ("daily", "review", "weakness", "custom"):
            return jsonify({"success": False, "error": "无效的练习类型"}), 400

        db: Session = get_db()
        service = LearningService(db)
        session = service.create_practice_session(
            user_id=user_id,
            title=title,
            practice_type=practice_type,
            total_count=total_count
        )

        return jsonify({
            "success": True,
            "session": {
                "id": session.id,
                "title": session.title,
                "practice_type": session.practice_type,
                "start_time": session.start_time.isoformat() if session.start_time else None,
                "status": session.status
            }
        }), 201

    except Exception as e:
        traceback.print_exc()
        current_app.logger.error(f"创建练习场次失败: {e}")
        return jsonify({"success": False, "error": "创建练习场次失败"}), 500


@learning_bp.route("/api/learning/sessions", methods=["GET"])
@jwt_required()
def get_practice_sessions():
    """获取练习场次列表"""
    try:
        user_id = int(get_jwt_identity())
        page = request.args.get("page", 1, type=int)
        page_size = request.args.get("page_size", 10, type=int)
        status = request.args.get("status")

        db: Session = get_db()
        service = LearningService(db)
        result = service.get_practice_sessions(
            user_id=user_id, page=page, page_size=page_size, status=status
        )

        return jsonify({"success": True, **result}), 200

    except Exception as e:
        traceback.print_exc()
        current_app.logger.error(f"获取练习场次列表失败: {e}")
        return jsonify({"success": False, "error": "获取练习场次列表失败"}), 500


@learning_bp.route("/api/learning/sessions/<int:session_id>", methods=["GET"])
@jwt_required()
def get_practice_session_detail(session_id):
    """获取练习场次详情"""
    try:
        user_id = int(get_jwt_identity())

        db: Session = get_db()
        service = LearningService(db)
        detail = service.get_practice_session_detail(session_id, user_id)

        if not detail:
            return jsonify({"success": False, "error": "练习场次不存在"}), 404

        return jsonify({"success": True, "session": detail}), 200

    except Exception as e:
        traceback.print_exc()
        current_app.logger.error(f"获取练习场次详情失败: {e}")
        return jsonify({"success": False, "error": "获取练习场次详情失败"}), 500


@learning_bp.route("/api/learning/sessions/<int:session_id>/complete", methods=["POST"])
@jwt_required()
def complete_practice_session(session_id):
    """完成练习场次"""
    try:
        user_id = int(get_jwt_identity())
        data = request.json or {}

        db: Session = get_db()
        service = LearningService(db)
        session = service.complete_practice_session(
            session_id=session_id,
            user_id=user_id,
            correct_count=data.get("correct_count"),
            total_time_spent=data.get("total_time_spent")
        )

        if not session:
            return jsonify({"success": False, "error": "练习场次不存在"}), 404

        return jsonify({
            "success": True,
            "message": "练习完成",
            "session": {
                "id": session.id,
                "status": session.status,
                "total_count": session.total_count,
                "correct_count": session.correct_count,
                "total_time_spent": session.total_time_spent
            }
        }), 200

    except Exception as e:
        traceback.print_exc()
        current_app.logger.error(f"完成练习场次失败: {e}")
        return jsonify({"success": False, "error": "完成练习场次失败"}), 500


@learning_bp.route("/api/learning/sessions/<int:session_id>/abandon", methods=["POST"])
@jwt_required()
def abandon_practice_session(session_id):
    """放弃练习场次"""
    try:
        user_id = int(get_jwt_identity())

        db: Session = get_db()
        service = LearningService(db)

        ps = service.db.query(PracticeSession).filter_by(
            id=session_id, user_id=user_id
        ).first()
        if not ps:
            return jsonify({"success": False, "error": "练习场次不存在"}), 404

        ps.status = 'abandoned'
        ps.end_time = utcnow()
        service.db.commit()

        return jsonify({"success": True, "message": "已放弃该练习"}), 200

    except Exception as e:
        traceback.print_exc()
        current_app.logger.error(f"放弃练习场次失败: {e}")
        return jsonify({"success": False, "error": "放弃练习场次失败"}), 500
