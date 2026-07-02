from __future__ import annotations

import sys
from pathlib import Path

# 允许从 tools/ 目录直接运行：python tools/test_auth_service.py
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.auth_service import AuthService
from app.database import get_db, SessionLocal

try:
    print('获取数据库会话...')
    db = get_db()
    auth_service = AuthService(db)

    # 测试用例
    test_cases = [
        {'username': 'test', 'password': '123456', 'description': '测试账号登录'},
        {'username': 'student', 'password': '123456', 'description': '学生账号登录'},
        {'username': 'admin', 'password': '123456', 'description': '用户端 admin 账号登录'},
        {'username': 'admin', 'password': 'wrong', 'description': '错误密码登录'},
    ]

    for test_case in test_cases:
        print(f'\n=== 测试: {test_case["description"]} ===')
        print(f'用户名: {test_case["username"]}')
        print(f'密码: {test_case["password"]}')

        try:
            user = auth_service.authenticate_user(test_case['username'], test_case['password'])
            if user:
                print(f'登录成功！用户信息: {user.username} ({user.email})')
            else:
                print('登录失败：用户名或密码错误')
        except Exception as e:
            print(f'测试失败: {e}')

    print('\n=== 测试完成 ===')

except Exception as e:
    print(f'错误: {e}')
    import traceback

    traceback.print_exc()
finally:
    SessionLocal.remove()
