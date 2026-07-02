import datetime
import secrets
import string
from datetime import timezone as _tz
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from app.config.settings import AppSettings
from app.database import User, Admin, PasswordResetRequest, utcnow

settings = AppSettings.from_env()

# 密码加密上下文
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

class AuthService:
    def __init__(self, db: Session):
        self.db = db
    
    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """验证密码"""
        return pwd_context.verify(plain_password, hashed_password)
    
    def get_password_hash(self, password: str) -> str:
        """获取密码哈希值"""
        return pwd_context.hash(password)
    
    def create_access_token(self, data: dict, expires_delta: Optional[datetime.timedelta] = None) -> str:
        """创建访问令牌"""
        to_encode = data.copy()
        if expires_delta:
            expire = datetime.datetime.now(_tz.utc) + expires_delta
        else:
            expire = datetime.datetime.now(_tz.utc) + datetime.timedelta(seconds=settings.jwt_expiration)
        to_encode.update({"exp": expire})
        encoded_jwt = jwt.encode(to_encode, settings.jwt_secret, algorithm="HS256")
        return encoded_jwt
    
    def register_user(self, username: str, email: str, password: str, nickname: str = None, grade: str = None) -> User:
        """注册新用户"""
        if len(password) < 6:
            raise ValueError("密码长度不能少于6位")

        # 检查用户名是否已存在
        existing_user = self.db.query(User).filter(
            (User.username == username) | (User.email == email)
        ).first()
        if existing_user:
            raise ValueError("用户名或邮箱已存在")
        
        # 创建新用户
        hashed_password = self.get_password_hash(password)
        new_user = User(
            username=username,
            email=email,
            password_hash=hashed_password,
            nickname=nickname or username,
            grade=grade
        )
        
        self.db.add(new_user)
        try:
            self.db.commit()
            self.db.refresh(new_user)
        except Exception:
            self.db.rollback()
            raise
        return new_user
    
    def authenticate_user(self, username: str, password: str) -> Optional[User]:
        """认证普通用户（仅查询 users 表，拒绝管理员帐号）"""
        user = self.db.query(User).filter(
            (User.username == username) | (User.email == username)
        ).first()
        if not user:
            return None
        if not self.verify_password(password, user.password_hash):
            return None

        pending_reset = self.db.query(PasswordResetRequest).filter(
            PasswordResetRequest.user_id == user.id,
            PasswordResetRequest.status == "pending"
        ).first()
        if pending_reset:
            raise ValueError("你的密码重置申请待审批，请联系管理员")

        if not user.is_active:
            raise ValueError("账号已被禁用，请联系管理员")
        # 管理员帐号不允许通过用户端登录
        if getattr(user, 'role', 'user') == 'admin':
            raise ValueError("管理员账号请使用管理后台登录")
        return user

    def authenticate_admin(self, username: str, password: str) -> Optional[Admin]:
        """认证管理员（仅查询 admins 表）"""
        admin = self.db.query(Admin).filter(Admin.username == username).first()
        if not admin:
            return None
        if not self.verify_password(password, admin.password_hash):
            return None
        if not admin.is_active:
            raise ValueError("该管理员账号已被禁用")
        return admin

    def create_admin(self, username: str, password: str) -> Admin:
        """创建管理员账号（admins 表，独立于用户表）"""
        existing = self.db.query(Admin).filter(Admin.username == username).first()
        if existing:
            raise ValueError("管理员账号已存在")
        admin = Admin(
            username=username,
            password_hash=self.get_password_hash(password)
        )
        self.db.add(admin)
        self.db.commit()
        self.db.refresh(admin)
        return admin

    def get_user_by_id(self, user_id: int) -> Optional[User]:
        """根据ID获取用户"""
        return self.db.query(User).filter(User.id == user_id).first()
    
    def update_user_profile(self, user_id: int, nickname: str = None, grade: str = None) -> User:
        """更新用户资料"""
        user = self.get_user_by_id(user_id)
        if not user:
            raise ValueError("用户不存在")
        
        if nickname:
            user.nickname = nickname
        if grade:
            user.grade = grade
        
        self.db.commit()
        self.db.refresh(user)
        return user
    
    def change_password(self, user_id: int, current_password: str, new_password: str) -> User:
        """修改密码"""
        user = self.get_user_by_id(user_id)
        if not user:
            raise ValueError("用户不存在")
        
        if not self.verify_password(current_password, user.password_hash):
            raise ValueError("当前密码不正确")
        
        if len(new_password) < 6:
            raise ValueError("新密码长度不少于6位")
        
        user.password_hash = self.get_password_hash(new_password)
        self.db.commit()
        self.db.refresh(user)
        return user
    
    # =====================================================
    # 管理员用户管理
    # =====================================================
    
    def list_users(self, page: int = 1, page_size: int = 10, keyword: str = None):
        """获取用户列表"""
        query = self.db.query(User)
        if keyword:
            query = query.filter(
                (User.username.contains(keyword)) |
                (User.email.contains(keyword)) |
                (User.nickname.contains(keyword))
            )
        total = query.count()
        users = query.order_by(User.id.asc()).offset((page - 1) * page_size).limit(page_size).all()
        return users, total
    
    def admin_create_user(self, username: str, email: str, password: str, nickname: str = None, grade: str = None) -> User:
        """管理员创建用户"""
        existing = self.db.query(User).filter(
            (User.username == username) | (User.email == email)
        ).first()
        if existing:
            raise ValueError("用户名或邮箱已存在")
        
        if len(password) < 6:
            raise ValueError("密码长度不少于6位")
        
        user = User(
            username=username,
            email=email,
            password_hash=self.get_password_hash(password),
            nickname=nickname or username,
            grade=grade
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user
    
    def admin_update_user(self, user_id: int, data: dict) -> User:
        """管理员更新用户"""
        user = self.get_user_by_id(user_id)
        if not user:
            raise ValueError("用户不存在")

        if 'nickname' in data and data['nickname']:
            user.nickname = data['nickname']
        if 'grade' in data:
            user.grade = data['grade']
        if 'email' in data and data['email']:
            existing = self.db.query(User).filter(
                User.email == data['email'], User.id != user_id
            ).first()
            if existing:
                raise ValueError("该邮箱已被其他用户使用")
            user.email = data['email']
        if 'password' in data and data['password']:
            if len(data['password']) < 6:
                raise ValueError("密码长度不少于6位")
            user.password_hash = self.get_password_hash(data['password'])

        self.db.commit()
        self.db.refresh(user)
        return user

    def set_user_role(self, user_id: int, role: str) -> User:
        """设置用户角色"""
        if role not in ('user', 'admin'):
            raise ValueError("角色只能是 user 或 admin")
        user = self.get_user_by_id(user_id)
        if not user:
            raise ValueError("用户不存在")
        user.role = role
        self.db.commit()
        self.db.refresh(user)
        return user

    def set_user_active(self, user_id: int, is_active: bool) -> User:
        """启用/禁用用户账号"""
        user = self.get_user_by_id(user_id)
        if not user:
            raise ValueError("用户不存在")
        user.is_active = is_active
        self.db.commit()
        self.db.refresh(user)
        return user
    
    def admin_delete_user(self, user_id: int) -> bool:
        """管理员删除用户"""
        user = self.get_user_by_id(user_id)
        if not user:
            raise ValueError("用户不存在")
        self.db.delete(user)
        self.db.commit()
        return True

    # =====================================================
    # 密码重置申请与审批
    # =====================================================

    def create_password_reset_request(self, account: str, reason: str = None) -> PasswordResetRequest:
        """用户提交密码重置申请（按用户名或邮箱匹配用户）。"""
        account = (account or "").strip()
        if not account:
            raise ValueError("请填写用户名或邮箱")

        user = self.db.query(User).filter(
            (User.username == account) | (User.email == account)
        ).first()
        if not user:
            raise ValueError("账号不存在")

        pending = self.db.query(PasswordResetRequest).filter(
            PasswordResetRequest.user_id == user.id,
            PasswordResetRequest.status == "pending"
        ).first()
        if pending:
            raise ValueError("你已有待审核的重置申请")

        req = PasswordResetRequest(
            user_id=user.id,
            account=account,
            reason=(reason or "").strip() or None,
            status="pending",
        )
        self.db.add(req)
        self.db.commit()
        self.db.refresh(req)
        return req

    def list_password_reset_requests(
        self,
        status: str = None,
        page: int = 1,
        page_size: int = 10,
        keyword: str = None,
    ):
        """管理员分页查看密码重置申请。"""
        query = self.db.query(PasswordResetRequest).join(User, PasswordResetRequest.user_id == User.id)

        if status:
            query = query.filter(PasswordResetRequest.status == status)
        if keyword:
            query = query.filter(
                (User.username.contains(keyword)) |
                (User.email.contains(keyword)) |
                (PasswordResetRequest.account.contains(keyword))
            )

        total = query.count()
        items = query.order_by(PasswordResetRequest.id.asc()).offset((page - 1) * page_size).limit(page_size).all()
        return items, total

    def review_password_reset_request(
        self,
        request_id: int,
        admin_id: int,
        action: str,
        review_note: str = None,
    ):
        """管理员审批密码重置申请。approve 时重置用户密码为默认密码 123456。"""
        req = self.db.query(PasswordResetRequest).filter(PasswordResetRequest.id == request_id).first()
        if not req:
            raise ValueError("申请不存在")
        if req.status != "pending":
            raise ValueError("该申请已处理")

        action = (action or "").strip().lower()
        if action not in ("approve", "reject"):
            raise ValueError("action 只能是 approve 或 reject")

        req.reviewed_by = admin_id
        req.reviewed_at = utcnow()
        req.review_note = (review_note or "").strip() or None

        default_password = "123456"
        if action == "approve":
            req.user.password_hash = self.get_password_hash(default_password)
            req.status = "approved"
        else:
            req.status = "rejected"

        self.db.commit()
        self.db.refresh(req)
        return req, default_password if action == "approve" else None

    @staticmethod
    def _generate_temp_password(length: int = 10) -> str:
        alphabet = string.ascii_letters + string.digits
        return ''.join(secrets.choice(alphabet) for _ in range(length))
