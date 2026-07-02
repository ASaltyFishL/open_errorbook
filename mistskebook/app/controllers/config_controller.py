from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.config_service import ConfigService
from app.controllers.auth_controller import admin_required

config_bp = Blueprint("config", __name__)

@config_bp.route("/api/configs", methods=["GET"])
@admin_required
def get_configs():
    """获取配置列表"""
    try:
        key = request.args.get("key")
        
        db: Session = get_db()
        config_service = ConfigService(db)
        
        if key:
            value = config_service.get_config(key)
            if value is None:
                return jsonify({"success": False, "error": "配置不存在"}), 404
            
            return jsonify({
                "success": True,
                "config": {
                    "key": key,
                    "value": value
                }
            }), 200
        else:
            configs = config_service.get_all_configs()
            return jsonify({"success": True, "configs": configs}), 200
        
    except Exception as e:
        return jsonify({"success": False, "error": "获取配置失败"}), 500

@config_bp.route("/api/configs", methods=["POST"])
@admin_required
def set_config():
    """设置配置"""
    try:
        data = request.json
        if not data or "key" not in data or "value" not in data:
            return jsonify({"success": False, "error": "缺少配置键名"}), 400
        
        key = data["key"]
        value = data["value"]
        description = data.get("description")
        
        db: Session = get_db()
        config_service = ConfigService(db)
        
        config = config_service.set_config(key, value, description)
        
        return jsonify({
            "success": True,
            "message": "配置设置成功",
            "config": {
                "key": config.config_key,
                "value": config.config_value,
                "description": config.description
            }
        }), 200
        
    except Exception as e:
        return jsonify({"success": False, "error": "设置配置失败"}), 500

@config_bp.route("/api/configs/<string:key>", methods=["DELETE"])
@admin_required
def delete_config(key):
    """删除配置"""
    try:
        db: Session = get_db()
        config_service = ConfigService(db)
        
        success = config_service.delete_config(key)
        if not success:
            return jsonify({"success": False, "error": "配置不存在"}), 404
        
        return jsonify({"success": True, "message": "配置删除成功"}), 200
        
    except Exception as e:
        return jsonify({"success": False, "error": "删除配置失败"}), 500

@config_bp.route("/api/configs/recommendation/weights", methods=["GET"])
@jwt_required()
def get_recommendation_weights():
    """获取当前用户的推荐算法权重"""
    try:
        user_id = int(get_jwt_identity())
        db: Session = get_db()
        config_service = ConfigService(db)
        
        weights = config_service.get_recommendation_weights(user_id=user_id)
        
        return jsonify({"success": True, "weights": weights}), 200
        
    except Exception as e:
        return jsonify({"success": False, "error": "获取推荐权重失败"}), 500

@config_bp.route("/api/configs/recommendation/weights", methods=["POST"])
@jwt_required()
def set_recommendation_weights():
    """设置当前用户的推荐算法权重"""
    try:
        user_id = int(get_jwt_identity())
        data = request.json
        if not data or "weights" not in data:
            return jsonify({"success": False, "error": "缺少权重数据"}), 400
        
        weights = data["weights"]
        
        db: Session = get_db()
        config_service = ConfigService(db)
        
        updated_weights = config_service.set_recommendation_weights(weights, user_id=user_id)
        
        return jsonify({
            "success": True,
            "message": "推荐权重设置成功",
            "weights": updated_weights
        }), 200
        
    except Exception as e:
        return jsonify({"success": False, "error": "设置推荐权重失败"}), 500

@config_bp.route("/api/system/info", methods=["GET"])
@jwt_required()
def get_system_info():
    """获取系统信息"""
    try:
        db: Session = get_db()
        config_service = ConfigService(db)
        
        info = config_service.get_system_info()
        
        return jsonify({"success": True, "info": info}), 200
        
    except Exception as e:
        return jsonify({"success": False, "error": "获取系统信息失败"}), 500

@config_bp.route("/api/configs/api", methods=["GET"])
@jwt_required()
def get_api_configs():
    """获取用户所有API配置列表"""
    try:
        user_id = int(get_jwt_identity())
        db: Session = get_db()
        config_service = ConfigService(db)
        
        configs = config_service.get_user_api_configs(user_id)
        provider_fields = config_service.get_provider_fields()
        
        return jsonify({
            "success": True,
            "configs": configs,
            "provider_fields": provider_fields
        }), 200
        
    except Exception as e:
        print(f"获取API配置失败: {str(e)}")
        return jsonify({"success": False, "error": "获取API配置失败"}), 500

@config_bp.route("/api/configs/api", methods=["POST"])
@jwt_required()
def create_api_config():
    """创建API配置"""
    try:
        user_id = int(get_jwt_identity())
        data = request.json
        if not data:
            return jsonify({"success": False, "error": "缺少配置数据"}), 400
        
        db: Session = get_db()
        config_service = ConfigService(db)
        
        config = config_service.create_api_config(user_id, data)
        
        return jsonify({
            "success": True,
            "message": "API配置创建成功",
            "config": config
        }), 201
        
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception as e:
        print(f"创建API配置失败: {str(e)}")
        return jsonify({"success": False, "error": "创建API配置失败"}), 500

@config_bp.route("/api/configs/api/<int:config_id>", methods=["PUT"])
@jwt_required()
def update_api_config(config_id):
    """更新API配置"""
    try:
        user_id = int(get_jwt_identity())
        data = request.json
        if not data:
            return jsonify({"success": False, "error": "缺少配置数据"}), 400
        
        db: Session = get_db()
        config_service = ConfigService(db)
        
        config = config_service.update_api_config(user_id, config_id, data)
        
        return jsonify({
            "success": True,
            "message": "API配置更新成功",
            "config": config
        }), 200
        
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception as e:
        print(f"更新API配置失败: {str(e)}")
        return jsonify({"success": False, "error": "更新API配置失败"}), 500

@config_bp.route("/api/configs/api/<int:config_id>", methods=["DELETE"])
@jwt_required()
def delete_api_config(config_id):
    """删除API配置"""
    try:
        user_id = int(get_jwt_identity())
        
        db: Session = get_db()
        config_service = ConfigService(db)
        
        config_service.delete_api_config(user_id, config_id)
        
        return jsonify({
            "success": True,
            "message": "API配置删除成功"
        }), 200
        
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception as e:
        print(f"删除API配置失败: {str(e)}")
        return jsonify({"success": False, "error": "删除API配置失败"}), 500

@config_bp.route("/api/configs/api/<int:config_id>/activate", methods=["POST"])
@jwt_required()
def activate_api_config(config_id):
    """激活指定API配置"""
    try:
        user_id = int(get_jwt_identity())
        
        db: Session = get_db()
        config_service = ConfigService(db)
        
        config = config_service.activate_api_config(user_id, config_id)
        
        return jsonify({
            "success": True,
            "message": "已切换为当前使用配置",
            "config": config
        }), 200
        
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception as e:
        print(f"激活API配置失败: {str(e)}")
        return jsonify({"success": False, "error": "激活API配置失败"}), 500

@config_bp.route("/api/configs/api/<int:config_id>/deactivate", methods=["POST"])
@jwt_required()
def deactivate_api_config(config_id):
    """停用指定API配置"""
    try:
        user_id = int(get_jwt_identity())
        
        db: Session = get_db()
        config_service = ConfigService(db)
        
        config = config_service.deactivate_api_config(user_id, config_id)
        
        return jsonify({
            "success": True,
            "message": "已停用该配置",
            "config": config
        }), 200
        
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception as e:
        print(f"停用API配置失败: {str(e)}")
        return jsonify({"success": False, "error": "停用API配置失败"}), 500

@config_bp.route("/api/configs/api/toggle-service", methods=["POST"])
@jwt_required()
def toggle_service_type():
    """开启/关闭某类服务（停用该类型下所有配置或激活最近的一个）"""
    try:
        user_id = int(get_jwt_identity())
        data = request.json
        if not data:
            return jsonify({"success": False, "error": "缺少请求数据"}), 400
        
        provider_type = data.get("provider_type")
        enabled = data.get("enabled", True)
        
        if provider_type not in ("ocr", "ai", "oss"):
            return jsonify({"success": False, "error": "无效的服务类型"}), 400
        
        db: Session = get_db()
        config_service = ConfigService(db)
        
        config_service.toggle_service_type(user_id, provider_type, enabled)
        
        return jsonify({
            "success": True,
            "message": f"{'已开启' if enabled else '已关闭'} {provider_type.upper()} 服务"
        }), 200
        
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception as e:
        print(f"切换服务状态失败: {str(e)}")
        return jsonify({"success": False, "error": "切换服务状态失败"}), 500

