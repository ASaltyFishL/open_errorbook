import traceback

from flask import Blueprint, jsonify, request, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.tag_service import TagService
from app.services.knowledge_graph_service import KnowledgeGraphService

tag_bp = Blueprint("tag", __name__)

@tag_bp.route("/api/tags", methods=["POST"])
@jwt_required()
def create_tag():
    """创建标签"""
    try:
        user_id = int(get_jwt_identity())
        data = request.json
        if not data or "name" not in data:
            return jsonify({"success": False, "error": "标签名称不能为空"}), 400
        
        name = data["name"]
        type = data.get("type", "custom")
        parent_id = data.get("parent_id")  # 可选父标签
        
        db: Session = get_db()
        tag_service = TagService(db)
        
        tag = tag_service.create_tag(name, type, parent_id, user_id=user_id)
        
        return jsonify({
            "success": True,
            "message": "标签创建成功",
            "tag": tag_service._tag_to_dict(tag)
        }), 201
        
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception as e:
        traceback.print_exc()
        current_app.logger.error(f"创建标签失败: {e}")
        return jsonify({"success": False, "error": "创建标签失败"}), 500

@tag_bp.route("/api/tags", methods=["GET"])
@jwt_required()
def get_tags():
    """获取标签列表"""
    try:
        user_id = int(get_jwt_identity())
        type = request.args.get("type")
        
        db: Session = get_db()
        tag_service = TagService(db)
        
        tags = tag_service.get_tags(type, user_id=user_id)
        
        return jsonify({
            "success": True,
            "tags": [tag_service._tag_to_dict(t) for t in tags]
        }), 200
        
    except Exception as e:
        traceback.print_exc()
        current_app.logger.error(f"获取标签列表失败: {e}")
        return jsonify({"success": False, "error": "获取标签列表失败"}), 500

@tag_bp.route("/api/tags/tree", methods=["GET"])
@jwt_required()
def get_tag_tree():
    """获取标签树（层级结构）"""""
    try:
        user_id = int(get_jwt_identity())
        type = request.args.get("type")
        db: Session = get_db()
        tag_service = TagService(db)
        tree = tag_service.get_tag_tree(type, user_id=user_id)
        return jsonify({"success": True, "tree": tree}), 200
    except Exception as e:
        traceback.print_exc()
        current_app.logger.error(f"获取标签树失败 {e}")
        return jsonify({"success": False, "error": "获取标签树失败"}), 500

@tag_bp.route("/api/tags/parents", methods=["GET"])
@jwt_required()
def get_parent_tags():
    """获取可作为父级的标签列表"""
    try:
        user_id = int(get_jwt_identity())
        type = request.args.get("type")
        db: Session = get_db()
        tag_service = TagService(db)
        parents = tag_service.get_parent_tags(type, user_id=user_id)
        return jsonify({
            "success": True,
            "tags": [{"id": t.id, "name": t.name, "type": t.type} for t in parents]
        }), 200
    except Exception as e:
        traceback.print_exc()
        current_app.logger.error(f"获取父标签失败 {e}")
        return jsonify({"success": False, "error": "获取父标签失败"}), 500

@tag_bp.route("/api/tags/<int:tag_id>", methods=["GET"])
@jwt_required()
def get_tag(tag_id):
    """获取标签详情"""
    try:
        db: Session = get_db()
        tag_service = TagService(db)
        
        tag = tag_service.get_tag_by_id(tag_id)
        if not tag:
            return jsonify({"success": False, "error": "标签不存在"}), 404
        
        return jsonify({
            "success": True,
            "tag": tag_service._tag_to_dict(tag)
        }), 200
        
    except Exception as e:
        traceback.print_exc()
        current_app.logger.error(f"获取标签详情失败: {e}")
        return jsonify({"success": False, "error": "获取标签详情失败"}), 500

@tag_bp.route("/api/tags/<int:tag_id>", methods=["PUT"])
@jwt_required()
def update_tag(tag_id):
    """更新标签"""
    try:
        user_id = int(get_jwt_identity())
        data = request.json
        if not data:
            return jsonify({"success": False, "error": "缺少请求数据"}), 400
        
        name = data.get("name")
        type = data.get("type")
        parent_id = data.get("parent_id", 'UNSET')  # 区分"未传"和"传null"        
        db: Session = get_db()
        tag_service = TagService(db)
        
        tag = tag_service.update_tag(tag_id, name, type, parent_id, user_id=user_id)
        
        return jsonify({
            "success": True,
            "message": "标签更新成功",
            "tag": tag_service._tag_to_dict(tag)
        }), 200
        
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception as e:
        traceback.print_exc()
        current_app.logger.error(f"更新标签失败: {e}")
        return jsonify({"success": False, "error": "更新标签失败"}), 500

@tag_bp.route("/api/tags/<int:tag_id>", methods=["DELETE"])
@jwt_required()
def delete_tag(tag_id):
    """删除标签"""
    try:
        user_id = int(get_jwt_identity())
        db: Session = get_db()
        tag_service = TagService(db)
        
        tag_service.delete_tag(tag_id, user_id=user_id)
        
        return jsonify({"success": True, "message": "标签删除成功"}), 200
        
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception as e:
        traceback.print_exc()
        current_app.logger.error(f"删除标签失败: {e}")
        return jsonify({"success": False, "error": "删除标签失败"}), 500

@tag_bp.route("/api/tags/import", methods=["POST"])
@jwt_required()
def import_tags():
    """导入标签"""
    try:
        user_id = int(get_jwt_identity())
        data = request.json
        if not data or "tags" not in data:
            return jsonify({"success": False, "error": "缺少标签数据"}), 400
        
        tags_data = data["tags"]
        
        db: Session = get_db()
        tag_service = TagService(db)
        
        imported_tags = tag_service.import_tags(tags_data, user_id=user_id)
        
        return jsonify({
            "success": True,
            "message": f"成功导入 {len(imported_tags)} 个标签",
            "tags": [tag_service._tag_to_dict(t) for t in imported_tags]
        }), 200
        
    except Exception as e:
        traceback.print_exc()
        current_app.logger.error(f"导入标签失败: {e}")
        return jsonify({"success": False, "error": "导入标签失败"}), 500

@tag_bp.route("/api/tags/export", methods=["GET"])
@jwt_required()
def export_tags():
    """导出标签"""
    try:
        user_id = int(get_jwt_identity())
        type = request.args.get("type")
        
        db: Session = get_db()
        tag_service = TagService(db)
        
        tags = tag_service.get_tags(type, user_id=user_id)
        
        data = [{
            "name": t.name,
            "type": t.type,
            "parent_name": t.parent.name if t.parent else None,
            "is_system": t.user_id is None
        } for t in tags]
        
        return jsonify({"success": True, "data": data}), 200
        
    except Exception as e:
        traceback.print_exc()
        current_app.logger.error(f"导出标签失败: {e}")
        return jsonify({"success": False, "error": "导出标签失败"}), 500

@tag_bp.route("/api/tags/statistics", methods=["GET"])
@jwt_required()
def get_tag_statistics():
    """获取标签统计信息"""
    try:
        user_id = int(get_jwt_identity())
        db: Session = get_db()
        tag_service = TagService(db)
        
        stats = tag_service.get_tag_statistics(user_id)
        
        return jsonify({"success": True, "statistics": stats}), 200
        
    except Exception as e:
        traceback.print_exc()
        current_app.logger.error(f"获取标签统计失败: {e}")
        return jsonify({"success": False, "error": "获取标签统计失败"}), 500

@tag_bp.route("/api/knowledge-graph", methods=["GET"])
@jwt_required()
def get_knowledge_graph():
    """获取知识图谱"""
    try:
        user_id = int(get_jwt_identity())
        db: Session = get_db()
        graph_service = KnowledgeGraphService(db)
        
        graph = graph_service.build_knowledge_graph(user_id)
        
        return jsonify({"success": True, "graph": graph}), 200
        
    except Exception as e:
        traceback.print_exc()
        current_app.logger.error(f"获取知识图谱失败: {e}")
        return jsonify({"success": False, "error": "获取知识图谱失败"}), 500

@tag_bp.route("/api/knowledge-graph/stats", methods=["GET"])
@jwt_required()
def get_knowledge_stats():
    """获取知识图谱统计信息"""
    try:
        user_id = int(get_jwt_identity())
        db: Session = get_db()
        graph_service = KnowledgeGraphService(db)
        
        stats = graph_service.get_knowledge_stats(user_id)
        
        return jsonify({"success": True, "statistics": stats}), 200
        
    except Exception as e:
        traceback.print_exc()
        current_app.logger.error(f"获取知识图谱统计失败: {e}")
        return jsonify({"success": False, "error": "获取知识图谱统计失败"}), 500
