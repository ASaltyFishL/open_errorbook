"""
将环境变量中的 API 配置写入 api_configs 表，关联用户 test (id=1)。
运行一次即可：python tools/seed_api_configs.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from app.database import SessionLocal
from sqlalchemy import text

db = SessionLocal()

aliyun_access_key_id = os.getenv("ALIYUN_ACCESS_KEY_ID", "").strip()
aliyun_access_key_secret = os.getenv("ALIYUN_ACCESS_KEY_SECRET", "").strip()
doubao_api_key = os.getenv("DOUBAO_API_KEY", "").strip()

if not aliyun_access_key_id or not aliyun_access_key_secret or not doubao_api_key:
    raise RuntimeError(
        "请先设置 ALIYUN_ACCESS_KEY_ID、ALIYUN_ACCESS_KEY_SECRET 和 DOUBAO_API_KEY 环境变量后再运行"
    )

# 1) 扩展 ENUM 加入 oss
db.execute(
    text(
        "ALTER TABLE api_configs MODIFY COLUMN provider_type "
        "ENUM('ocr','ai','oss') NOT NULL "
        "COMMENT '服务类型：ocr=文字识别, ai=AI智能, oss=对象存储'"
    )
)
db.commit()
print("[1/4] ALTER TABLE OK — provider_type 现在支持 oss")

# 2) 清理 user_id=1 的旧配置
db.execute(text("DELETE FROM api_configs WHERE user_id = 1"))
db.commit()
print("[2/4] 已清理 user test 旧配置")

# 3) 插入三条配置
configs = [
    {
        "name": "阿里云 OCR 默认",
        "type": "ocr",
        "provider": "aliyun",
        "data": {
            "access_key_id": aliyun_access_key_id,
            "access_key_secret": aliyun_access_key_secret,
        },
    },
    {
        "name": "阿里云 OSS 默认",
        "type": "oss",
        "provider": "aliyun_oss",
        "data": {
            "access_key_id": aliyun_access_key_id,
            "access_key_secret": aliyun_access_key_secret,
            "oss_endpoint": "oss-cn-shenzhen.aliyuncs.com",
            "bucket_name": "mymistakebook",
        },
    },
    {
        "name": "豆包 AI 默认",
        "type": "ai",
        "provider": "doubao",
        "data": {
            "api_key": doubao_api_key,
            "model": "doubao-seed-1-6-lite-251015",
        },
    },
]

for cfg in configs:
    db.execute(
        text(
            "INSERT INTO api_configs "
            "(user_id, config_name, provider_type, provider, config_data, is_active, created_at, updated_at) "
            "VALUES (1, :name, :type, :provider, :data, 1, NOW(), NOW())"
        ),
        {
            "name": cfg["name"],
            "type": cfg["type"],
            "provider": cfg["provider"],
            "data": json.dumps(cfg["data"]),
        },
    )

db.commit()
print("[3/4] 已插入 3 条 API 配置")

# 4) 验证
rows = db.execute(
    text(
        "SELECT id, config_name, provider_type, provider, is_active "
        "FROM api_configs WHERE user_id = 1"
    )
).fetchall()
print("[4/4] 验证结果：")
for r in rows:
    print(f"  id={r[0]}  {r[1]}  type={r[2]}  provider={r[3]}  active={r[4]}")

SessionLocal.remove()
print("\n✓ 完成！")
