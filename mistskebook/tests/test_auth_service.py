"""AuthService 单元测试"""

import pytest
from app.services.auth_service import AuthService
from app.database import User, Admin, PasswordResetRequest


class TestAuthServicePassword:
    """密码哈希与验证"""

    def test_hash_and_verify(self, db):
        svc = AuthService(db)
        hashed = svc.get_password_hash("secret123")
        assert hashed != "secret123"
        assert svc.verify_password("secret123", hashed) is True
        assert svc.verify_password("wrong", hashed) is False


class TestAuthServiceRegister:
    """用户注册"""

    def test_register_success(self, db):
        svc = AuthService(db)
        user = svc.register_user("alice", "alice@test.com", "123456")
        assert user.id is not None
        assert user.username == "alice"
        assert user.nickname == "alice"  # 默认用 username

    def test_register_with_nickname(self, db):
        svc = AuthService(db)
        user = svc.register_user("bob", "bob@test.com", "123456", nickname="小明", grade="高二")
        assert user.nickname == "小明"
        assert user.grade == "高二"

    def test_register_duplicate_username(self, db):
        svc = AuthService(db)
        svc.register_user("dup", "dup1@test.com", "123456")
        with pytest.raises(ValueError, match="用户名或邮箱已存在"):
            svc.register_user("dup", "dup2@test.com", "123456")

    def test_register_duplicate_email(self, db):
        svc = AuthService(db)
        svc.register_user("u1", "same@test.com", "123456")
        with pytest.raises(ValueError, match="用户名或邮箱已存在"):
            svc.register_user("u2", "same@test.com", "123456")


class TestAuthServiceAuthenticate:
    """用户 / 管理员认证"""

    def test_authenticate_user_success(self, db, seed_user):
        svc = AuthService(db)
        user = svc.authenticate_user("testuser", "123456")
        assert user is not None
        assert user.id == seed_user.id

    def test_authenticate_user_by_email(self, db, seed_user):
        svc = AuthService(db)
        user = svc.authenticate_user("test@example.com", "123456")
        assert user is not None

    def test_authenticate_user_wrong_password(self, db, seed_user):
        svc = AuthService(db)
        assert svc.authenticate_user("testuser", "wrong") is None

    def test_authenticate_user_not_found(self, db):
        svc = AuthService(db)
        assert svc.authenticate_user("ghost", "123456") is None

    def test_authenticate_disabled_user(self, db):
        """禁用的用户不能登录"""
        from passlib.context import CryptContext
        pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")
        user = User(
            username="disabled",
            email="disabled@test.com",
            password_hash=pwd.hash("123456"),
            is_active=False,
        )
        db.add(user)
        db.flush()

        svc = AuthService(db)
        with pytest.raises(ValueError, match="账号已被禁用"):
            svc.authenticate_user("disabled", "123456")

    def test_authenticate_user_blocked_when_reset_pending(self, db, seed_user):
        svc = AuthService(db)
        svc.create_password_reset_request("testuser", "忘记密码")

        with pytest.raises(ValueError, match="待审批"):
            svc.authenticate_user("testuser", "123456")

    def test_authenticate_admin_success(self, db, seed_admin):
        svc = AuthService(db)
        admin = svc.authenticate_admin("admin", "admin123456")
        assert admin is not None
        assert admin.id == seed_admin.id

    def test_authenticate_admin_wrong_password(self, db, seed_admin):
        svc = AuthService(db)
        assert svc.authenticate_admin("admin", "wrong") is None

    def test_create_admin(self, db):
        svc = AuthService(db)
        admin = svc.create_admin("new_admin", "pass123")
        assert admin.id is not None
        assert admin.username == "new_admin"

    def test_create_admin_duplicate(self, db, seed_admin):
        svc = AuthService(db)
        with pytest.raises(ValueError, match="管理员账号已存在"):
            svc.create_admin("admin", "pass")


class TestAuthServiceProfile:
    """用户资料管理"""

    def test_get_user_by_id(self, db, seed_user):
        svc = AuthService(db)
        user = svc.get_user_by_id(seed_user.id)
        assert user is not None
        assert user.username == "testuser"

    def test_get_user_not_found(self, db):
        svc = AuthService(db)
        assert svc.get_user_by_id(9999) is None

    def test_update_profile(self, db, seed_user):
        svc = AuthService(db)
        user = svc.update_user_profile(seed_user.id, nickname="新昵称", grade="高三")
        assert user.nickname == "新昵称"
        assert user.grade == "高三"

    def test_update_profile_not_found(self, db):
        svc = AuthService(db)
        with pytest.raises(ValueError, match="用户不存在"):
            svc.update_user_profile(9999, nickname="x")

    def test_change_password(self, db, seed_user):
        svc = AuthService(db)
        user = svc.change_password(seed_user.id, "123456", "new_password")
        assert svc.verify_password("new_password", user.password_hash)

    def test_change_password_wrong_current(self, db, seed_user):
        svc = AuthService(db)
        with pytest.raises(ValueError, match="当前密码不正确"):
            svc.change_password(seed_user.id, "wrong", "new")

    def test_change_password_too_short(self, db, seed_user):
        svc = AuthService(db)
        with pytest.raises(ValueError, match="新密码长度不少于6位"):
            svc.change_password(seed_user.id, "123456", "12")


class TestAuthServiceAdmin:
    """管理员用户管理"""

    def test_list_users(self, db, seed_user):
        svc = AuthService(db)
        users, total = svc.list_users()
        assert total >= 1

    def test_list_users_with_keyword(self, db, seed_user):
        svc = AuthService(db)
        users, total = svc.list_users(keyword="testuser")
        assert total == 1

    def test_admin_create_user(self, db):
        svc = AuthService(db)
        user = svc.admin_create_user("managed", "managed@test.com", "123456")
        assert user.id is not None

    def test_admin_create_user_short_password(self, db):
        svc = AuthService(db)
        with pytest.raises(ValueError, match="密码长度不少于6位"):
            svc.admin_create_user("x", "x@test.com", "12")

    def test_admin_update_user(self, db, seed_user):
        svc = AuthService(db)
        user = svc.admin_update_user(seed_user.id, {"nickname": "管理员改的"})
        assert user.nickname == "管理员改的"

    def test_set_user_role(self, db, seed_user):
        svc = AuthService(db)
        user = svc.set_user_role(seed_user.id, "admin")
        assert user.role == "admin"

    def test_set_user_role_invalid(self, db, seed_user):
        svc = AuthService(db)
        with pytest.raises(ValueError, match="角色只能是"):
            svc.set_user_role(seed_user.id, "superuser")

    def test_set_user_active(self, db, seed_user):
        svc = AuthService(db)
        user = svc.set_user_active(seed_user.id, False)
        assert user.is_active is False

    def test_admin_delete_user(self, db, seed_user):
        svc = AuthService(db)
        result = svc.admin_delete_user(seed_user.id)
        assert result is True
        assert svc.get_user_by_id(seed_user.id) is None


class TestPasswordResetRequest:
    """密码重置申请与审批"""

    def test_create_password_reset_request(self, db, seed_user):
        svc = AuthService(db)
        req = svc.create_password_reset_request("testuser", "忘记密码")
        assert req.id is not None
        assert req.user_id == seed_user.id
        assert req.status == "pending"

    def test_create_password_reset_request_duplicate_pending(self, db, seed_user):
        svc = AuthService(db)
        svc.create_password_reset_request("testuser")
        with pytest.raises(ValueError, match="待审核"):
            svc.create_password_reset_request("test@example.com")

    def test_review_password_reset_request_approve(self, db, seed_user, seed_admin):
        svc = AuthService(db)
        req = svc.create_password_reset_request("testuser")
        reviewed, temp_password = svc.review_password_reset_request(req.id, seed_admin.id, "approve", "电话核验")

        assert reviewed.status == "approved"
        assert reviewed.reviewed_by == seed_admin.id
        assert temp_password is not None
        assert temp_password == "123456"
        assert svc.authenticate_user("testuser", temp_password) is not None

    def test_review_password_reset_request_reject(self, db, seed_user, seed_admin):
        svc = AuthService(db)
        req = svc.create_password_reset_request("testuser")
        reviewed, temp_password = svc.review_password_reset_request(req.id, seed_admin.id, "reject", "信息不全")

        assert reviewed.status == "rejected"
        assert temp_password is None

    def test_list_password_reset_requests(self, db, seed_user):
        svc = AuthService(db)
        svc.create_password_reset_request("testuser", "1")
        items, total = svc.list_password_reset_requests(status="pending", page=1, page_size=10)
        assert total >= 1
        assert len(items) >= 1
