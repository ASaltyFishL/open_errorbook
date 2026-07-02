import traceback
from datetime import timedelta
from functools import wraps
from flask import Blueprint, jsonify, request, current_app
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity, get_jwt
from sqlalchemy.orm import Session

from app.database import get_db, utcnow
from app.services.auth_service import AuthService
from app.database import Admin as AdminModel

auth_bp = Blueprint("auth", __name__)


# =====================================================
# 验权装饰器
# =====================================================

def admin_required(fn):
    """管理员权限装饰器：必须登录且 role='admin'"""
    @wraps(fn)
    @jwt_required()
    def wrapper(*args, **kwargs):
        claims = get_jwt()
        if claims.get('role') != 'admin':
            return jsonify({'success': False, 'error': '权限不足，需要管理员身份'}), 403
        return fn(*args, **kwargs)
    return wrapper

@auth_bp.route("/api/auth/register", methods=["POST"])
def register():
    """用户注册"""
    try:
        data = request.json
        if not data:
            return jsonify({"success": False, "error": "缺少请求数据"}), 400
        
        username = data.get("username")
        email = data.get("email")
        password = data.get("password")
        nickname = data.get("nickname")
        grade = data.get("grade")
        
        if not username or not email or not password:
            return jsonify({"success": False, "error": "用户名、邮箱和密码不能为空"}), 400
        
        db: Session = get_db()
        auth_service = AuthService(db)
        
        user = auth_service.register_user(
            username=username,
            email=email,
            password=password,
            nickname=nickname,
            grade=grade
        )
        
        # Create access token with role claim.
        access_token = create_access_token(
            identity=str(user.id),
            additional_claims={'role': 'user'}
        )

        return jsonify({
            "success": True,
            "message": "注册成功",
            "user": {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "nickname": user.nickname,
                "grade": user.grade,
                "role": "user"
            },
            "access_token": access_token
        }), 201
        
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception as e:
        return jsonify({"success": False, "error": "注册失败，请稍后重试"}), 500

@auth_bp.route("/api/auth/admin/login", methods=["POST"])
def admin_login():
    """管理员登录（独立存储，与用户帐号完全隔离）"""
    try:
        data = request.json
        if not data:
            return jsonify({"success": False, "error": "缺少请求数据"}), 400

        username = data.get("username")
        password = data.get("password")

        if not username or not password:
            return jsonify({"success": False, "error": "用户名和密码不能为空"}), 400

        db: Session = get_db()
        auth_service = AuthService(db)

        admin = auth_service.authenticate_admin(username, password)
        if not admin:
            return jsonify({"success": False, "error": "管理员账号或密码错误"}), 401

        access_token = create_access_token(
            identity=str(admin.id),
            additional_claims={"role": "admin", "admin_id": admin.id}
        )

        return jsonify({
            "success": True,
            "message": "登录成功",
            "user": {
                "id": admin.id,
                "username": admin.username,
                "role": "admin"
            },
            "access_token": access_token
        }), 200

    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 403
    except Exception as e:
        return jsonify({"success": False, "error": "登录失败，请稍后重试"}), 500


@auth_bp.route("/api/auth/login", methods=["POST"])
def login():
    """用户登录"""
    try:
        data = request.json
        if not data:
            return jsonify({"success": False, "error": "缺少请求数据"}), 400
        
        username = data.get("username")
        password = data.get("password")
        
        if not username or not password:
            return jsonify({"success": False, "error": "用户名和密码不能为空"}), 400
        
        db: Session = get_db()
        auth_service = AuthService(db)
        
        user = auth_service.authenticate_user(username, password)
        if not user:
            return jsonify({"success": False, "error": "用户名或密码错误"}), 401
        # 创建访问令牌（携带role）
        access_token = create_access_token(
            identity=str(user.id),
            additional_claims={'role': user.role}
        )

        return jsonify({
            "success": True,
            "message": "登录成功",
            "user": {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "nickname": user.nickname,
                "grade": user.grade,
                "role": user.role
            },
            "access_token": access_token
        }), 200

    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 403
    except Exception as e:
        return jsonify({"success": False, "error": "登录失败，请稍后重试"}), 500

@auth_bp.route("/api/auth/profile", methods=["GET"])
@jwt_required()
def get_profile():
    """获取用户/管理员信息"""
    try:
        claims = get_jwt()
        role = claims.get('role', 'user')
        user_id = int(get_jwt_identity())
        db: Session = get_db()

        # 管理员令牌——从 admins 表查询
        if role == 'admin':
            admin_id = claims.get('admin_id', user_id)
            admin = db.query(AdminModel).filter(AdminModel.id == admin_id).first()
            if not admin:
                return jsonify({"success": False, "error": "管理员不存在"}), 404
            return jsonify({
                "success": True,
                "user": {
                    "id": admin.id,
                    "username": admin.username,
                    "role": "admin",
                    "is_active": admin.is_active,
                    "created_at": admin.created_at.isoformat() if admin.created_at else None
                }
            }), 200

        # 普通用户令牌——从 users 表查询
        auth_service = AuthService(db)
        user = auth_service.get_user_by_id(user_id)
        if not user:
            return jsonify({"success": False, "error": "用户不存在"}), 404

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
                "created_at": user.created_at.isoformat()
            }
        }), 200

    except Exception as e:
        return jsonify({"success": False, "error": "获取用户信息失败"}), 500

@auth_bp.route("/api/auth/profile", methods=["PUT"])
@jwt_required()
def update_profile():
    """更新用户资料"""
    try:
        user_id = int(get_jwt_identity())
        data = request.json
        
        if not data:
            return jsonify({"success": False, "error": "缺少请求数据"}), 400
        
        nickname = data.get("nickname")
        grade = data.get("grade")
        
        db: Session = get_db()
        auth_service = AuthService(db)
        
        user = auth_service.update_user_profile(
            user_id=user_id,
            nickname=nickname,
            grade=grade
        )
        
        return jsonify({
            "success": True,
            "message": "资料更新成功",
            "user": {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "nickname": user.nickname,
                "grade": user.grade
            }
        }), 200
        
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception as e:
        return jsonify({"success": False, "error": "更新失败，请稍后重试"}), 500

@auth_bp.route("/api/auth/change-password", methods=["POST"])
@jwt_required()
def change_password():
    """修改密码"""
    try:
        user_id = int(get_jwt_identity())
        data = request.json
        
        if not data:
            return jsonify({"success": False, "error": "缺少请求数据"}), 400
        
        current_password = data.get("current_password")
        new_password = data.get("new_password")
        
        if not current_password or not new_password:
            return jsonify({"success": False, "error": "请填写当前密码和新密码"}), 400
        
        db: Session = get_db()
        auth_service = AuthService(db)
        
        auth_service.change_password(user_id, current_password, new_password)
        
        return jsonify({"success": True, "message": "密码修改成功"}), 200
        
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception as e:
        return jsonify({"success": False, "error": "密码修改失败"}), 500

@auth_bp.route("/api/auth/logout", methods=["POST"])
@jwt_required()
def logout():
    """用户登出"""
    # JWT 是无状态的，客户端删除令牌即可
    return jsonify({"success": True, "message": "登出成功"}), 200


@auth_bp.route("/api/auth/password-reset-request", methods=["POST"])
def password_reset_request():
    """提交密码重置申请（由管理员审批）。"""
    try:
        data = request.json or {}
        account = data.get("account")
        reason = data.get("reason")

        db: Session = get_db()
        auth_service = AuthService(db)
        auth_service.create_password_reset_request(account=account, reason=reason)

        return jsonify({
            "success": True,
            "message": "申请已提交，请等待管理员审批"
        }), 200
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception as e:
        current_app.logger.exception("password-reset-request failed: %s", e)
        return jsonify({"success": False, "error": "提交申请失败"}), 500


# =====================================================
# 管理员用户管理接口
# =====================================================

@auth_bp.route("/api/admin/users", methods=["GET"])
@admin_required
def admin_list_users():
    """获取用户列表"""
    try:
        page = int(request.args.get("page", 1))
        page_size = int(request.args.get("page_size", 10))
        keyword = request.args.get("keyword", "").strip() or None

        db: Session = get_db()
        auth_service = AuthService(db)

        users, total = auth_service.list_users(page, page_size, keyword)

        return jsonify({
            "success": True,
            "users": [{
                "id": u.id,
                "username": u.username,
                "email": u.email,
                "nickname": u.nickname,
                "grade": u.grade,
                "role": u.role,
                "is_active": u.is_active,
                "created_at": u.created_at.isoformat() if u.created_at else None
            } for u in users],
            "total": total,
            "page": page,
            "page_size": page_size
        }), 200
    except Exception as e:
        print(f"获取用户列表失败: {e}")
        return jsonify({"success": False, "error": "获取用户列表失败"}), 500


@auth_bp.route("/api/admin/users", methods=["POST"])
@admin_required
def admin_create_user():
    """管理员添加用户"""
    try:
        data = request.json
        if not data:
            return jsonify({"success": False, "error": "缺少请求数据"}), 400

        username = data.get("username", "").strip()
        email = data.get("email", "").strip()
        password = data.get("password", "").strip()

        if not username or not email or not password:
            return jsonify({"success": False, "error": "用户名、邮箱和密码不能为空"}), 400

        db: Session = get_db()
        auth_service = AuthService(db)

        user = auth_service.admin_create_user(
            username=username,
            email=email,
            password=password,
            nickname=data.get("nickname"),
            grade=data.get("grade")
        )

        return jsonify({
            "success": True,
            "message": "用户创建成功",
            "user": {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "nickname": user.nickname,
                "grade": user.grade,
                "created_at": user.created_at.isoformat() if user.created_at else None
            }
        }), 201
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception as e:
        print(f"创建用户失败: {e}")
        return jsonify({"success": False, "error": "创建用户失败"}), 500


@auth_bp.route("/api/admin/users/<int:user_id>", methods=["PUT"])
@admin_required
def admin_update_user(user_id):
    """管理员更新用户信息"""
    try:
        data = request.json
        if not data:
            return jsonify({"success": False, "error": "缺少请求数据"}), 400

        db: Session = get_db()
        auth_service = AuthService(db)

        user = auth_service.admin_update_user(user_id, data)

        return jsonify({
            "success": True,
            "message": "用户更新成功",
            "user": {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "nickname": user.nickname,
                "grade": user.grade,
                "created_at": user.created_at.isoformat() if user.created_at else None
            }
        }), 200
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception as e:
        print(f"更新用户失败: {e}")
        return jsonify({"success": False, "error": "更新用户失败"}), 500


@auth_bp.route("/api/admin/users/<int:user_id>", methods=["DELETE"])
@admin_required
def admin_delete_user(user_id):
    """管理员删除用户"""
    try:
        # 管理员 identity 来自 admins 表，与 users 表无关，无需 self-check
        db: Session = get_db()
        auth_service = AuthService(db)

        auth_service.admin_delete_user(user_id)

        return jsonify({"success": True, "message": "用户已删除"}), 200
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception as e:
        print(f"删除用户失败: {e}")
        return jsonify({"success": False, "error": "删除用户失败"}), 500


@auth_bp.route("/api/admin/system-stats", methods=["GET"])
@admin_required
def get_system_stats():
    """获取系统统计信息（管理员）"""
    try:
        from app.database import User, Mistake, LearningRecord
        from sqlalchemy import func
        from datetime import datetime, timedelta

        db: Session = get_db()

        # 总用户数
        total_users = db.query(func.count(User.id)).scalar() or 0

        # 今日新增用户
        today_start = utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        new_users_today = db.query(func.count(User.id)).filter(
            User.created_at >= today_start
        ).scalar() or 0

        # 总错题数
        total_mistakes = db.query(func.count(Mistake.id)).filter(
            Mistake.is_deleted == False
        ).scalar() or 0

        # 今日新增错题
        new_mistakes_today = db.query(func.count(Mistake.id)).filter(
            Mistake.is_deleted == False,
            Mistake.created_at >= today_start
        ).scalar() or 0

        # 总练习次数
        total_practices = db.query(func.count(LearningRecord.id)).scalar() or 0

        # 今日练习次数
        new_practices_today = db.query(func.count(LearningRecord.id)).filter(
            LearningRecord.attempt_date >= today_start
        ).scalar() or 0

        # 7天每日数据
        daily_stats = []
        for i in range(6, -1, -1):
            day_start = utcnow().replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=i)
            day_end = day_start + timedelta(days=1)
            day_mistakes = db.query(func.count(Mistake.id)).filter(
                Mistake.is_deleted == False,
                Mistake.created_at >= day_start, Mistake.created_at < day_end
            ).scalar() or 0
            day_practices = db.query(func.count(LearningRecord.id)).filter(
                LearningRecord.attempt_date >= day_start, LearningRecord.attempt_date < day_end
            ).scalar() or 0
            daily_stats.append({
                'date': day_start.strftime('%m-%d'),
                'mistakes': day_mistakes,
                'practices': day_practices
            })

        # 最近操作的用户列表（最近登录过的用户：按id 倒序取最近注册的10人）
        recent_users = db.query(User).order_by(User.created_at.desc()).limit(10).all()
        recent_user_list = [{
            'id': u.id,
            'username': u.username,
            'nickname': u.nickname or u.username,
            'created_at': u.created_at.isoformat() if u.created_at else None
        } for u in recent_users]

        return jsonify({
            'success': True,
            'stats': {
                'total_users': total_users,
                'new_users_today': new_users_today,
                'total_mistakes': total_mistakes,
                'new_mistakes_today': new_mistakes_today,
                'total_practices': total_practices,
                'new_practices_today': new_practices_today,
                'daily_stats': daily_stats,
                'recent_users': recent_user_list
            }
        }), 200
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': '获取系统统计失败'}), 500

@auth_bp.route("/api/admin/users/<int:user_id>/role", methods=["PATCH"])
@admin_required
def admin_set_role(user_id):
    """管理员修改用户角色"""
    try:
        current_user_id = int(get_jwt_identity())
        if current_user_id == user_id:
            return jsonify({"success": False, "error": "不能修改自己的角色"}), 400

        data = request.json or {}
        role = data.get("role")
        if not role:
            return jsonify({"success": False, "error": "缺少 role 字段"}), 400

        db: Session = get_db()
        auth_service = AuthService(db)
        user = auth_service.set_user_role(user_id, role)

        return jsonify({
            "success": True,
            "message": f"角色已更新为 {role}",
            "user": {"id": user.id, "username": user.username, "role": user.role}
        }), 200
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception as e:
        return jsonify({"success": False, "error": "修改角色失败"}), 500


@auth_bp.route("/api/admin/users/<int:user_id>/status", methods=["PATCH"])
@admin_required
def admin_set_status(user_id):
    """管理员启用/禁用账号"""
    try:
        current_user_id = int(get_jwt_identity())
        if current_user_id == user_id:
            return jsonify({"success": False, "error": "不能修改自己的账号状态"}), 400

        data = request.json or {}
        if "is_active" not in data:
            return jsonify({"success": False, "error": "缺少 is_active 字段"}), 400

        db: Session = get_db()
        auth_service = AuthService(db)
        user = auth_service.set_user_active(user_id, bool(data["is_active"]))
        status_text = "已启用" if user.is_active else "已禁用"

        return jsonify({
            "success": True,
            "message": f"账号{status_text}",
            "user": {"id": user.id, "username": user.username, "is_active": user.is_active}
        }), 200
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception as e:
        return jsonify({"success": False, "error": "修改账号状态失败"}), 500


@auth_bp.route("/api/admin/password-reset-requests", methods=["GET"])
@admin_required
def admin_list_password_reset_requests():
    """管理员查看密码重置申请列表。"""
    try:
        page = int(request.args.get("page", 1))
        page_size = int(request.args.get("page_size", 10))
        status = request.args.get("status")
        keyword = request.args.get("keyword", "").strip() or None

        db: Session = get_db()
        auth_service = AuthService(db)
        items, total = auth_service.list_password_reset_requests(
            status=status,
            page=page,
            page_size=page_size,
            keyword=keyword,
        )

        return jsonify({
            "success": True,
            "requests": [{
                "id": r.id,
                "user_id": r.user_id,
                "username": r.user.username if r.user else None,
                "email": r.user.email if r.user else None,
                "account": r.account,
                "reason": r.reason,
                "status": r.status,
                "review_note": r.review_note,
                "requested_at": r.requested_at.isoformat() if r.requested_at else None,
                "reviewed_at": r.reviewed_at.isoformat() if r.reviewed_at else None,
                "reviewed_by": r.reviewed_by,
            } for r in items],
            "total": total,
            "page": page,
            "page_size": page_size,
        }), 200
    except Exception:
        return jsonify({"success": False, "error": "获取重置申请失败"}), 500


@auth_bp.route("/api/admin/password-reset-requests/<int:request_id>/review", methods=["POST"])
@admin_required
def admin_review_password_reset_request(request_id):
    """管理员审批密码重置申请。"""
    try:
        admin_id = int(get_jwt_identity())
        data = request.json or {}
        action = data.get("action")
        review_note = data.get("review_note")

        db: Session = get_db()
        auth_service = AuthService(db)
        req, temp_password = auth_service.review_password_reset_request(
            request_id=request_id,
            admin_id=admin_id,
            action=action,
            review_note=review_note,
        )

        payload = {
            "success": True,
            "message": "审批完成",
            "request": {
                "id": req.id,
                "status": req.status,
                "review_note": req.review_note,
                "reviewed_at": req.reviewed_at.isoformat() if req.reviewed_at else None,
                "reviewed_by": req.reviewed_by,
            }
        }
        if temp_password:
            payload["temp_password"] = temp_password
            payload["message"] = "已通过并生成临时密码"

        return jsonify(payload), 200
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception:
        return jsonify({"success": False, "error": "审批失败"}), 500