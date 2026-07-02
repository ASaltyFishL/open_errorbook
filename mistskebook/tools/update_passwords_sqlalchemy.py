from __future__ import annotations

import sys
from pathlib import Path

# 允许从 tools/ 目录直接运行：python tools/update_passwords_sqlalchemy.py
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from passlib.context import CryptContext

from app.database import get_db, SessionLocal, User

# 密码加密上下文
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# 生成新的密码哈希
password = "123456"
new_hash = pwd_context.hash(password)
print(f'新生成的密码哈希: {new_hash}')
print(f'密码验证结果: {pwd_context.verify(password, new_hash)}')

try:
    print('\n获取数据库会话...')
    db = get_db()

    # 更新所有用户的密码哈希
    users = db.query(User).all()
    for user in users:
        user.password_hash = new_hash
        print(f'更新用户: {user.username}')

    db.commit()
    print(f'成功更新 {len(users)} 个用户的密码哈希值')

    # 验证更新结果
    updated_users = db.query(User).all()
    for user in updated_users:
        verify_result = pwd_context.verify(password, user.password_hash)
        print(f'用户: {user.username}, 验证结果: {verify_result}')

    print('\n密码更新完成！')

except Exception as e:
    print(f'错误: {e}')
    import traceback

    traceback.print_exc()
finally:
    SessionLocal.remove()
