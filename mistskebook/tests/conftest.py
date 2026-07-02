"""
全局测试 fixtures —— 基于 SQLite in-memory，不依赖 MySQL。

核心思路：
1. 创建只属于测试的 engine / session / Base.metadata
2. 每条测试用例自动回滚，互不干扰
3. 提供一组常用的 seed 数据（用户、管理员、标签、错题等）
"""

import os
import sys
import pytest

# 确保 app 包能被导入
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, scoped_session

# ---------- 重建 ORM 元数据 ----------
from app.database import Base, User, Admin, Tag, Mistake, MistakeTag, \
    LearningProgress, LearningRecord, PracticeSession, ApiConfig, SystemConfig, \
    UserRecommendationWeight

# SQLite in-memory，每次测试会话创建一次
TEST_ENGINE = create_engine("sqlite:///:memory:", echo=False)

# SQLite 需要开启外键约束
@event.listens_for(TEST_ENGINE, "connect")
def _set_sqlite_pragma(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


@pytest.fixture(scope="session", autouse=True)
def _create_tables():
    """测试会话开始时建表，结束时销毁"""
    Base.metadata.create_all(bind=TEST_ENGINE)
    yield
    Base.metadata.drop_all(bind=TEST_ENGINE)


@pytest.fixture()
def db():
    """
    每条测试用例获取独立的 Session。
    用例结束后自动回滚，避免数据泄漏到下一条用例。
    """
    connection = TEST_ENGINE.connect()
    transaction = connection.begin()
    Session = sessionmaker(bind=connection)
    session = Session()

    yield session

    session.close()
    transaction.rollback()
    connection.close()


# ──────────────────────────────────────────────
# Seed-data helpers
# ──────────────────────────────────────────────

@pytest.fixture()
def seed_user(db):
    """创建一个普通测试用户并返回"""
    from passlib.context import CryptContext
    pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")
    user = User(
        username="testuser",
        email="test@example.com",
        password_hash=pwd.hash("123456"),
        nickname="测试用户",
        grade="高一",
    )
    db.add(user)
    db.flush()
    return user


@pytest.fixture()
def seed_admin(db):
    """创建一个管理员"""
    from passlib.context import CryptContext
    pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")
    admin = Admin(
        username="admin",
        password_hash=pwd.hash("admin123456"),
    )
    db.add(admin)
    db.flush()
    return admin


@pytest.fixture()
def seed_tags(db, seed_user):
    """创建一组系统标签 + 用户标签，返回 dict"""
    system_tag = Tag(name="时态", type="knowledge_point", user_id=None)
    system_child = Tag(name="一般现在时", type="knowledge_point", user_id=None)
    db.add_all([system_tag, system_child])
    db.flush()
    system_child.parent_id = system_tag.id

    user_tag = Tag(name="我的标签", type="custom", user_id=seed_user.id)
    db.add(user_tag)
    db.flush()

    return {
        "system_parent": system_tag,
        "system_child": system_child,
        "user_tag": user_tag,
    }


@pytest.fixture()
def seed_mistake(db, seed_user):
    """创建一道错题并关联标签"""
    tag = Tag(name="从句", type="knowledge_point", user_id=None)
    db.add(tag)
    db.flush()

    mistake = Mistake(
        user_id=seed_user.id,
        question="The book ____ on the desk is mine.",
        correct_answer="which is",
        analysis="定语从句",
        difficulty=3,
        source="manual",
    )
    db.add(mistake)
    db.flush()

    mt = MistakeTag(mistake_id=mistake.id, tag_id=tag.id)
    db.add(mt)
    db.flush()

    return {"mistake": mistake, "tag": tag, "user": seed_user}
