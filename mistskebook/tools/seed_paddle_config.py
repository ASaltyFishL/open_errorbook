"""追加 PaddleOCR (AI Studio) 配置到用户 test"""
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from app.database import SessionLocal
from sqlalchemy import text

db = SessionLocal()

# 插入 PaddleOCR 配置
db.execute(
    text(
        "INSERT INTO api_configs "
        "(user_id, config_name, provider_type, provider, config_data, is_active, created_at, updated_at) "
        "VALUES (1, :name, 'ocr', 'paddle', :data, 1, NOW(), NOW())"
    ),
    {
        "name": "PaddleOCR AI Studio",
        "data": json.dumps({
            "access_token": "19e858e5efba98acfe645d1f32473ff5d027695b",
            "ocr_url": "",
        }),
    },
)
db.commit()

# 验证全部配置
rows = db.execute(
    text(
        "SELECT id, config_name, provider_type, provider, is_active "
        "FROM api_configs WHERE user_id = 1 ORDER BY id"
    )
).fetchall()
for r in rows:
    print(f"  id={r[0]}  {r[1]}  type={r[2]}  provider={r[3]}  active={r[4]}")

SessionLocal.remove()
print("\n✓ PaddleOCR 配置已添加")
