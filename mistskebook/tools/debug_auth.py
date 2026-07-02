from __future__ import annotations

import sys
from pathlib import Path

# 允许从 tools/ 目录直接运行：python tools/debug_auth.py
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.database import get_db, SessionLocal, User
from app.services.auth_service import AuthService, pwd_context

try:
    print('获取数据库会话...')
    db = get_db()
    auth_service = AuthService(db)

    # 测试1：直接查询用户
    print('\n=== 测试1：直接查询用户 ===')
    admin_user = db.query(User).filter_by(username='admin').first()
    if admin_user:
        print(f'Admin用户存在: {admin_user.username} ({admin_user.email})')
        print(f'密码哈希: {admin_user.password_hash}')
    else:
        print('Admin用户不存在')

    # 测试2：验证密码哈希
    print('\n=== 测试2：验证密码哈希 ===')
    if admin_user:
        password = '123456'
        verify_result = pwd_context.verify(password, admin_user.password_hash)
        print(f'密码验证结果: {verify_result}')
        print(f'密码: {password}')
        print(f'哈希值: {admin_user.password_hash}')

    # 测试3：测试authenticate_user方法的查询部分
    print('\n=== 测试3：测试用户查询 ===')
    test_username = 'admin'
    # 测试用户名查询
    user_by_username = db.query(User).filter(User.username == test_username).first()
    print(f'按用户名查询: {user_by_username.username if user_by_username else None}')
    # 测试邮箱查询
    user_by_email = db.query(User).filter(User.email == test_username).first()
    print(f'按邮箱查询: {user_by_email.email if user_by_email else None}')
    # 测试OR查询
    user_by_or = db.query(User).filter((User.username == test_username) | (User.email == test_username)).first()
    print(f'按OR查询: {user_by_or.username if user_by_or else None}')

    # 测试4：完整的authenticate_user测试
    print('\n=== 测试4：完整的authenticate_user测试 ===')
    try:
        user = auth_service.authenticate_user('admin', '123456')
        if user:
            print('登录成功！')
        else:
            print('登录失败')
    except Exception as e:
        print(f'错误: {e}')

    print('\n=== 测试完成 ===')

except Exception as e:
    print(f'错误: {e}')
    import traceback

    traceback.print_exc()
finally:
    SessionLocal.remove()
