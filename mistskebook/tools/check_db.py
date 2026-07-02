from __future__ import annotations

import sys
from pathlib import Path

# 允许从 tools/ 目录直接运行：python tools/check_db.py
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.database import get_db, SessionLocal, User

try:
    print('连接数据库...')
    db = get_db()

    print('查询用户表...')
    users = db.query(User).all()

    print('用户列表:')
    for user in users:
        print(
            f"ID: {user.id}, 用户名: {user.username}, 邮箱: {user.email}, 昵称: {user.nickname}, 年级: {user.grade}"
        )

    print(f'总用户数: {len(users)}')

    # 检查是否存在admin用户
    admin_user = db.query(User).filter_by(username='admin').first()
    if admin_user:
        print('\nAdmin用户存在:')
        print(f"ID: {admin_user.id}, 用户名: {admin_user.username}, 邮箱: {admin_user.email}")
    else:
        print('\nAdmin用户不存在！')

    # 检查是否存在test用户
    test_user = db.query(User).filter_by(username='test').first()
    if test_user:
        print('\nTest用户存在:')
        print(f"ID: {test_user.id}, 用户名: {test_user.username}, 邮箱: {test_user.email}")
    else:
        print('\nTest用户不存在！')

    print('\n数据库检查完成！')

except Exception as e:
    print(f"错误: {e}")
    import traceback

    traceback.print_exc()
    print('请检查MySQL服务是否启动，以及数据库是否初始化。')
finally:
    SessionLocal.remove()
