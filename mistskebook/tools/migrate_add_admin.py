"""
数据库迁移：管理员表独立化
- 创建独立的 admins 表（与 users 表完全隔离）
- 在 admins 表创建默认管理员账号
运行方式（从 mistskebook 目录）：python tools/migrate_add_admin.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import text
from app.database import engine, Base, Admin
from app.database import SessionLocal
from app.services.auth_service import AuthService


def run():
    print("=" * 60)
    print("数据库迁移：管理员表独立化")
    print("=" * 60)

    # 创建 admins 表（如果不存在）
    Base.metadata.create_all(bind=engine, tables=[Admin.__table__])
    print("✓ admins 表已就绪")

    db = SessionLocal()
    auth_service = AuthService(db)

    try:
        existing = db.query(Admin).filter(Admin.username == "admin").first()
        if not existing:
            admin = auth_service.create_admin(username="admin", password="123456")
            print(f"✓ 默认管理员创建成功 (用户名: admin, 密码: 123456, id={admin.id})")
        else:
            print(f"  管理员 'admin' 已存在 (id={existing.id})，跳过")
    finally:
        SessionLocal.remove()

    print("\n迁移完成。请用管理员账号从 /admin/login 登录，普通用户账号不再通用。")


if __name__ == "__main__":
    run()
    print("=" * 60)


if __name__ == "__main__":
    run()
