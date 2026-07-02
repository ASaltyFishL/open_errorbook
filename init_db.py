# -*- coding: utf-8 -*-
"""
快速初始化数据库
"""
import sys
import os
from pathlib import Path

# 设置Python路径
sys.path.insert(0, str(Path(__file__).parent / "mistskebook"))
os.chdir(str(Path(__file__).parent / "mistskebook"))

# 在Windows上设置输出编码为UTF-8
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

print("=" * 60)
print("初始化数据库...")
print("=" * 60)

try:
    from app.config.settings import AppSettings
    from app.database import engine, Base, User
    from sqlalchemy import text
    
    settings = AppSettings.from_env()
    print(f"✓ 配置加载成功")
    print(f"  数据库: MySQL {settings.db_user}@{settings.db_host}:{settings.db_port}/{settings.db_name}")
    
    # 使用SQLAlchemy创建所有表（自动处理编码）
    print("\n创建表结构...")
    Base.metadata.create_all(bind=engine)
    print("✓ 所有表创建成功")
    
    # 检查用户表
    from app.database import SessionLocal
    db = SessionLocal()
    user_count = db.query(User).count()
    print(f"✓ 用户表检查成功，当前用户数: {user_count}")
    
    # 创建测试用户（如果不存在）
    from app.services.auth_service import AuthService
    auth_service = AuthService(db)
    
    # 检查测试用户是否存在
    test_user = db.query(User).filter(User.username == "test").first()
    if not test_user:
        print("\n创建测试用户...")
        test_user = auth_service.register_user(
            username="test",
            email="test@example.com",
            password="123456",
            nickname="测试用户",
            grade="高一"
        )
        print(f"✓ 测试用户创建成功 (ID: {test_user.id})")
    else:
        print(f"✓ 测试用户已存在 (ID: {test_user.id}, 用户名: {test_user.username})")
    
    db.close()
    
    print("\n" + "=" * 60)
    print("✓ 数据库初始化完成!")
    print("=" * 60)
    print("\n可用的测试账户:")
    print("  用户名: test")
    print("  密码: 123456")
    print("  邮箱: test@example.com")
    
except Exception as e:
    print(f"\n✗ 初始化失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
