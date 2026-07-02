import os
from sqlalchemy import create_engine, Column, Integer, String, Text, Boolean, DateTime, ForeignKey, Float, Enum, JSON, DECIMAL, inspect, text
from sqlalchemy.orm import sessionmaker, relationship, scoped_session, declarative_base
from datetime import datetime, timezone, timedelta

from app.config.settings import AppSettings

# 北京时间 UTC+8
_CST = timezone(timedelta(hours=8))


def _now():
    """北京时间（无时区标记，与数据库 naive datetime 一致）"""
    return datetime.now(_CST).replace(tzinfo=None)


def utcnow():
    """返回当前北京时间（无时区标记），兼容旧调用名称"""
    return datetime.now(_CST).replace(tzinfo=None)

settings = AppSettings.from_env()

# 创建 MySQL 数据库引擎
engine = create_engine(
    f"mysql+pymysql://{settings.db_user}:{settings.db_password}@{settings.db_host}:{settings.db_port}/{settings.db_name}",
    pool_pre_ping=True,
    pool_recycle=3600,
    pool_size=10,
    max_overflow=20,
)
_session_factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
SessionLocal = scoped_session(_session_factory)
Base = declarative_base()


def get_db():
    """获取当前线程/请求的数据库会话（scoped_session 自动复用）"""
    return SessionLocal()


def shutdown_session(exception=None):
    """请求结束时移除 scoped_session，归还连接到连接池"""
    SessionLocal.remove()

# =====================================================
# 用户表
# =====================================================
class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    nickname = Column(String(50))
    grade = Column(String(20))
    role = Column(String(20), nullable=False, default='user')  # 'user' | 'admin'
    is_active = Column(Boolean, nullable=False, default=True)   # 管理员可停用
    created_at = Column(DateTime, default=_now)
    updated_at = Column(DateTime, default=_now, onupdate=_now)
    
    # 关系
    mistakes = relationship("Mistake", back_populates="user")
    tags = relationship("Tag", back_populates="user")
    learning_progress = relationship("LearningProgress", back_populates="user")
    learning_records = relationship("LearningRecord", back_populates="user")
    practice_sessions = relationship("PracticeSession", back_populates="user")
    api_configs = relationship("ApiConfig", back_populates="user")
    password_reset_requests = relationship("PasswordResetRequest", back_populates="user")

# =====================================================
# 管理员表（独立存储，与用户表完全隔离）
# =====================================================
class Admin(Base):
    __tablename__ = "admins"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, default=_now)
    updated_at = Column(DateTime, default=_now, onupdate=_now)
    reviewed_password_resets = relationship("PasswordResetRequest", back_populates="reviewer")


# =====================================================
# 密码重置申请表
# =====================================================
class PasswordResetRequest(Base):
    __tablename__ = "password_reset_requests"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    account = Column(String(100), nullable=False)  # 用户提交的账号/邮箱
    reason = Column(String(255), nullable=True)
    status = Column(String(20), nullable=False, default="pending")  # pending/approved/rejected
    reviewed_by = Column(Integer, ForeignKey("admins.id"), nullable=True)
    review_note = Column(String(255), nullable=True)
    requested_at = Column(DateTime, default=_now)
    reviewed_at = Column(DateTime, nullable=True)

    user = relationship("User", back_populates="password_reset_requests")
    reviewer = relationship("Admin", back_populates="reviewed_password_resets")

# =====================================================
# 标签表（支持系统预设和用户自定义）
# =====================================================
class Tag(Base):
    __tablename__ = "tags"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), nullable=False)
    type = Column(String(20), default='custom')  # knowledge_point, question_type, error_reason, custom
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # NULL=系统预设
    parent_id = Column(Integer, ForeignKey("tags.id"), nullable=True)  # 父标签ID，NULL=顶级标签
    created_at = Column(DateTime, default=_now)
    
    # 关系
    user = relationship("User", back_populates="tags")
    parent = relationship("Tag", remote_side=[id], backref="children")
    mistake_tags = relationship("MistakeTag", back_populates="tag")
    learning_progress = relationship("LearningProgress", back_populates="tag")

# =====================================================
# 标签关系表（先修/易混淆/关联）
# =====================================================
class TagRelationship(Base):
    __tablename__ = "tag_relationships"

    id = Column(Integer, primary_key=True, index=True)
    source_tag_id = Column(Integer, ForeignKey("tags.id", ondelete="CASCADE"), nullable=False)
    target_tag_id = Column(Integer, ForeignKey("tags.id", ondelete="CASCADE"), nullable=False)
    relationship_type = Column(String(20), nullable=False)  # prerequisite / confusable / related
    weight = Column(Float, default=1.0)
    description = Column(String(200), nullable=True)
    created_at = Column(DateTime, default=_now)

    # 关系
    source_tag = relationship("Tag", foreign_keys=[source_tag_id])
    target_tag = relationship("Tag", foreign_keys=[target_tag_id])

# =====================================================
# 错题表（核心表）
# =====================================================
class Mistake(Base):
    __tablename__ = "mistakes"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # 题目内容
    question = Column(Text, nullable=False)
    options = Column(JSON, nullable=True)  # 选择题选项 {"A":"...", "B":"..."}
    correct_answer = Column(Text, nullable=False)
    user_wrong_answer = Column(Text, nullable=True)  # 用户当时的错误答案
    analysis = Column(Text, nullable=True)
    
    # 题目属性
    question_type = Column(String(20), default='other')  # choice, fill_blank, translation, writing, other
    difficulty = Column(Integer, default=3)  # 1-5
    source = Column(String(20), default='manual')  # ocr, manual
    image_path = Column(String(500), nullable=True)
    
    # 状态
    is_archived = Column(Boolean, default=False)
    is_deleted = Column(Boolean, nullable=False, default=False)
    deleted_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=_now)
    updated_at = Column(DateTime, default=_now, onupdate=_now)
    
    # 关系
    user = relationship("User", back_populates="mistakes")
    tags = relationship("MistakeTag", back_populates="mistake")
    learning_records = relationship("LearningRecord", back_populates="mistake")

# =====================================================
# 错题-标签关联表
# =====================================================
class MistakeTag(Base):
    __tablename__ = "mistake_tags"
    
    id = Column(Integer, primary_key=True, index=True)
    mistake_id = Column(Integer, ForeignKey("mistakes.id"), nullable=False)
    tag_id = Column(Integer, ForeignKey("tags.id"), nullable=False)
    
    # 关系
    mistake = relationship("Mistake", back_populates="tags")
    tag = relationship("Tag", back_populates="mistake_tags")

# =====================================================
# 学习进度表（按知识点跟踪掌握程度）
# =====================================================
class LearningProgress(Base):
    __tablename__ = "learning_progress"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    tag_id = Column(Integer, ForeignKey("tags.id"), nullable=False)
    
    mastery_level = Column(String(20), default="陌生")  # 陌生/熟悉/掌握
    mastery_score = Column(Float, default=0.0)  # 0.00-1.00
    review_count = Column(Integer, default=0)
    correct_count = Column(Integer, default=0)  # 答对次数
    last_reviewed_at = Column(DateTime, nullable=True)
    
    # 关系
    user = relationship("User", back_populates="learning_progress")
    tag = relationship("Tag", back_populates="learning_progress")

# =====================================================
# 练习场次表（将多条学习记录归集为一次练习）
# =====================================================
class PracticeSession(Base):
    __tablename__ = "practice_sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # 场次基本信息
    title = Column(String(100), nullable=True)  # 练习标题
    practice_type = Column(String(20), default='daily')  # daily/review/weakness/custom
    
    # 时间信息
    start_time = Column(DateTime, default=_now)
    end_time = Column(DateTime, nullable=True)
    
    # 统计信息
    total_count = Column(Integer, default=0)
    correct_count = Column(Integer, default=0)
    total_time_spent = Column(Integer, nullable=True)  # 总耗时（秒）
    
    # 状态
    status = Column(String(20), default='in_progress')  # in_progress/completed/abandoned
    
    # 关系
    user = relationship("User", back_populates="practice_sessions")
    records = relationship("LearningRecord", back_populates="session")

# =====================================================
# 学习记录表（每次练习的详细记录）
# =====================================================
class LearningRecord(Base):
    __tablename__ = "learning_records"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    mistake_id = Column(Integer, ForeignKey("mistakes.id"), nullable=False)
    session_id = Column(Integer, ForeignKey("practice_sessions.id"), nullable=True)  # 所属练习场次
    
    attempt_date = Column(DateTime, default=_now)
    is_correct = Column(Boolean, default=False)
    user_answer = Column(Text, nullable=True)  # 本次作答内容
    score = Column(Integer, nullable=True)  # 0-100，主观题自评
    time_spent = Column(Integer, nullable=True)  # 答题耗时（秒）
    
    # 关系
    user = relationship("User", back_populates="learning_records")
    mistake = relationship("Mistake", back_populates="learning_records")
    session = relationship("PracticeSession", back_populates="records")

# =====================================================
# API配置表（用户级别的API密钥管理）
# =====================================================
class ApiConfig(Base):
    __tablename__ = "api_configs"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    config_name = Column(String(100), nullable=False)  # 用户自定义名称
    provider_type = Column(String(10), nullable=False)  # ocr / ai
    provider = Column(String(50), nullable=False)  # baidu / aliyun / doubao
    config_data = Column(JSON, nullable=False)  # API密钥和参数
    
    is_active = Column(Boolean, default=False)  # 是否为当前激活配置
    is_valid = Column(Boolean, nullable=True)  # 密钥是否验证通过
    last_tested_at = Column(DateTime, nullable=True)
    
    created_at = Column(DateTime, default=_now)
    updated_at = Column(DateTime, default=_now, onupdate=_now)
    
    # 关系
    user = relationship("User", back_populates="api_configs")

# =====================================================
# 系统配置表
# =====================================================
class SystemConfig(Base):
    __tablename__ = "system_config"
    
    id = Column(Integer, primary_key=True, index=True)
    config_key = Column(String(100), unique=True, nullable=False, name='config_key')
    config_value = Column(Text, nullable=True, name='config_value')
    description = Column(String(255), nullable=True)
    updated_at = Column(DateTime, default=_now, onupdate=_now)

# =====================================================
# 用户推荐权重表（每个用户独立配置）
# =====================================================
class UserRecommendationWeight(Base):
    __tablename__ = "user_recommendation_weights"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    weights = Column(JSON, nullable=False)  # {"knowledge_frequency":0.25, ...}
    updated_at = Column(DateTime, default=_now, onupdate=_now)

    user = relationship("User")

# 初始化数据库
def _ensure_mistake_soft_delete_columns():
    """为已存在的 mistakes 表补齐逻辑删除字段。"""
    inspector = inspect(engine)
    if "mistakes" not in inspector.get_table_names():
        return

    column_names = {column["name"] for column in inspector.get_columns("mistakes")}
    statements = []

    if "is_deleted" not in column_names:
        statements.append("ALTER TABLE mistakes ADD COLUMN is_deleted BOOLEAN NOT NULL DEFAULT 0")
    if "deleted_at" not in column_names:
        statements.append("ALTER TABLE mistakes ADD COLUMN deleted_at DATETIME NULL")

    if not statements:
        return

    with engine.begin() as connection:
        for statement in statements:
            connection.execute(text(statement))


def init_db():
    Base.metadata.create_all(bind=engine)
    _ensure_mistake_soft_delete_columns()
    print("Database initialized successfully!")

if __name__ == "__main__":
    init_db()
