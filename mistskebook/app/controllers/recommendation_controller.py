from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.recommendation_service import RecommendationService
from app.services.inference_service import InferenceService
from app.services.config_service import ConfigService

recommendation_bp = Blueprint("recommendation", __name__)

@recommendation_bp.route("/api/recommendations", methods=["GET"])
@jwt_required()
def get_recommendations():
    """获取推荐的错题"""
    try:
        user_id = int(get_jwt_identity())
        limit = request.args.get("count", type=int) or request.args.get("limit", type=int) or 10
        category = request.args.get("category")
        tag_name = request.args.get("tag_name")
        min_difficulty = request.args.get("min_difficulty", type=int)
        max_difficulty = request.args.get("max_difficulty", type=int)
        
        db: Session = get_db()
        
        # 获取权重参数（查询参数优先 → 用户配置 → 默认值）
        weights = {}
        for weight_name in ["knowledge_frequency", "error_severity", "review_interval", "question_repetition", "mastery_level"]:
            weight_value = request.args.get(weight_name, type=float)
            if weight_value is not None:
                weights[weight_name] = weight_value
        
        
        if not weights:
            config_service = ConfigService(db)
            weights = config_service.get_recommendation_weights(user_id=user_id)
        
        recommendation_service = RecommendationService(db)
        
        
        effective_tag = tag_name or category
        
        recommendations = recommendation_service.get_recommended_mistakes(
            user_id=user_id,
            limit=limit,
            weights=weights if weights else None,
            tag_name=effective_tag,
            min_difficulty=min_difficulty,
            max_difficulty=max_difficulty
        )
        
        return jsonify({
            "success": True,
            "recommendations": recommendations
        }), 200
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "error": "获取推荐失败"}), 500

@recommendation_bp.route("/api/recommendations/daily", methods=["GET"])
@jwt_required()
def get_daily_recommendations():
    """获取每日推荐"""
    try:
        user_id = int(get_jwt_identity())
        limit = request.args.get("limit", 5, type=int)
        
        db: Session = get_db()
        recommendation_service = RecommendationService(db)
        
        recommendations = recommendation_service.get_daily_recommendation(
            user_id=user_id,
            limit=limit
        )
        
        return jsonify({
            "success": True,
            "recommendations": recommendations
        }), 200
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "error": "获取每日推荐失败"}), 500

@recommendation_bp.route("/api/recommendations/weakness", methods=["GET"])
@jwt_required()
def get_weakness_recommendations():
    """获取薄弱点推荐"""
    try:
        user_id = int(get_jwt_identity())
        limit = request.args.get("limit", 10, type=int)
        
        db: Session = get_db()
        recommendation_service = RecommendationService(db)
        
        recommendations = recommendation_service.get_weakness_recommendation(
            user_id=user_id,
            limit=limit
        )
        
        return jsonify({
            "success": True,
            "recommendations": recommendations
        }), 200
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "error": "获取薄弱点推荐失败"}), 500

@recommendation_bp.route("/api/recommendations/smart", methods=["GET"])
@jwt_required()
def get_smart_recommendations():
    """获取推理增强的智能推荐"""
    try:
        user_id = int(get_jwt_identity())
        limit = request.args.get("limit", 10, type=int)

        db: Session = get_db()
        recommendation_service = RecommendationService(db)

        result = recommendation_service.get_smart_recommendation(
            user_id=user_id,
            limit=limit
        )

        return jsonify({
            "success": True,
            **result
        }), 200

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "error": "获取智能推荐失败"}), 500

@recommendation_bp.route("/api/recommendations/insights", methods=["GET"])
@jwt_required()
def get_learning_insights():
    """获取学习推理洞察（根因追溯、易混淆、薄弱簇）"""
    try:
        user_id = int(get_jwt_identity())

        db: Session = get_db()
        inference_service = InferenceService(db)

        insights = inference_service.get_all_insights(user_id)

        return jsonify({
            "success": True,
            **insights
        }), 200

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "error": "获取学习洞察失败"}), 500
