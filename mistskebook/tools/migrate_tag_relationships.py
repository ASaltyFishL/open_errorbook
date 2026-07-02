#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
迁移脚本：创建 tag_relationships 表并插入预设英语知识关系
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import SessionLocal, Tag, engine
from sqlalchemy import text


def migrate():
    session = SessionLocal()
    conn = engine.connect()

    # 1. 创建 tag_relationships 表（如果不存在）
    print("[1/3] 创建 tag_relationships 表...")
    conn.execute(text("""
        CREATE TABLE IF NOT EXISTS tag_relationships (
            id INT PRIMARY KEY AUTO_INCREMENT COMMENT '关系ID',
            source_tag_id INT NOT NULL COMMENT '源标签ID',
            target_tag_id INT NOT NULL COMMENT '目标标签ID',
            relationship_type ENUM('prerequisite', 'confusable', 'related') NOT NULL COMMENT '关系类型',
            weight FLOAT DEFAULT 1.0 COMMENT '关系强度',
            description VARCHAR(200) DEFAULT NULL COMMENT '关系说明',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',

            UNIQUE KEY uk_tag_relationship (source_tag_id, target_tag_id, relationship_type),
            INDEX idx_source (source_tag_id),
            INDEX idx_target (target_tag_id),
            INDEX idx_type (relationship_type),

            FOREIGN KEY (source_tag_id) REFERENCES tags(id) ON DELETE CASCADE,
            FOREIGN KEY (target_tag_id) REFERENCES tags(id) ON DELETE CASCADE
        ) ENGINE=InnoDB COMMENT='标签关系表（先修/易混淆/关联）'
    """))
    conn.commit()
    print("   表已创建")

    # 2. 查找标签名称到 ID 的映射
    print("[2/3] 查找系统预设标签...")
    tags = session.query(Tag).filter(Tag.user_id == None).all()
    name_to_id = {t.name: t.id for t in tags}

    required = ['时态', '语态', '从句', '非谓语动词', '虚拟语气',
                '名词', '代词', '冠词', '介词', '形容词副词', '情态动词',
                '动词短语', '词汇辨析', '固定搭配']

    missing = [n for n in required if n not in name_to_id]
    if missing:
        print(f"   缺少标签: {missing}，中止迁移")
        return

    for n, i in sorted(name_to_id.items(), key=lambda x: x[1]):
        print(f"   {n} -> id={i}")

    # 3. 插入预设关系
    print("[3/3] 插入知识关系数据...")

    def get(name):
        return name_to_id[name]

    relationships = [
        # ---- prerequisite（先修）：source 是 target 的基础 ----
        (get('时态'), get('虚拟语气'), 'prerequisite', 1.0, '理解时态才能学好虚拟语气'),
        (get('时态'), get('语态'), 'prerequisite', 1.0, '时态是语态变化的基础'),
        (get('名词'), get('冠词'), 'prerequisite', 0.8, '理解名词才能正确使用冠词'),
        (get('代词'), get('从句'), 'prerequisite', 0.8, '关系代词是从句的引导词'),
        (get('介词'), get('动词短语'), 'prerequisite', 0.9, '介词搭配是动词短语的核心'),
        (get('介词'), get('固定搭配'), 'prerequisite', 0.8, '介词是很多固定搭配的组成部分'),
        (get('从句'), get('非谓语动词'), 'prerequisite', 0.9, '从句简化为非谓语结构'),
        (get('形容词副词'), get('词汇辨析'), 'prerequisite', 0.7, '词性理解是词汇辨析的基础'),
        (get('名词'), get('代词'), 'prerequisite', 0.6, '代词替代名词，需先理解名词'),

        # ---- confusable（易混淆）：双向存储 ----
        (get('时态'), get('语态'), 'confusable', 1.0, '时态和语态变形容易混淆'),
        (get('语态'), get('时态'), 'confusable', 1.0, '语态和时态变形容易混淆'),
        (get('从句'), get('非谓语动词'), 'confusable', 1.0, '定语从句和非谓语修饰容易混淆'),
        (get('非谓语动词'), get('从句'), 'confusable', 1.0, '非谓语和定语从句修饰容易混淆'),
        (get('形容词副词'), get('介词'), 'confusable', 0.7, '修饰语角色容易混淆'),
        (get('介词'), get('形容词副词'), 'confusable', 0.7, '介词和形容词副词修饰容易混淆'),
        (get('动词短语'), get('固定搭配'), 'confusable', 0.8, '动词短语和固定搭配边界模糊'),
        (get('固定搭配'), get('动词短语'), 'confusable', 0.8, '固定搭配和动词短语边界模糊'),
        (get('词汇辨析'), get('固定搭配'), 'confusable', 0.8, '近义词辨析和固定搭配容易混用'),
        (get('固定搭配'), get('词汇辨析'), 'confusable', 0.8, '固定搭配和近义词辨析容易混用'),

        # ---- related（关联）：双向存储，经常一起出错 ----
        (get('冠词'), get('名词'), 'related', 0.9, '冠词必须搭配名词使用'),
        (get('名词'), get('冠词'), 'related', 0.9, '名词常涉及冠词选择'),
        (get('虚拟语气'), get('从句'), 'related', 0.9, '虚拟语气常出现在条件从句中'),
        (get('从句'), get('虚拟语气'), 'related', 0.9, '条件从句中常用虚拟语气'),
        (get('情态动词'), get('虚拟语气'), 'related', 0.8, '情态动词在虚拟语气中有特殊用法'),
        (get('虚拟语气'), get('情态动词'), 'related', 0.8, '虚拟语气中常用情态动词'),
        (get('情态动词'), get('时态'), 'related', 0.7, '情态动词有时态变化'),
        (get('时态'), get('情态动词'), 'related', 0.7, '时态涉及情态动词的形式'),
        (get('代词'), get('名词'), 'related', 0.7, '代词与名词形成指代关系'),
        (get('名词'), get('代词'), 'related', 0.7, '名词常被代词替代'),
        (get('形容词副词'), get('词汇辨析'), 'related', 0.7, '词性区分和词义辨析关联'),
        (get('词汇辨析'), get('形容词副词'), 'related', 0.7, '词汇辨析常涉及词性区分'),
    ]

    inserted = 0
    skipped = 0
    for src, tgt, rtype, weight, desc in relationships:
        # 跳过已存在的
        exists = conn.execute(text(
            "SELECT 1 FROM tag_relationships WHERE source_tag_id=:s AND target_tag_id=:t AND relationship_type=:r"
        ), {"s": src, "t": tgt, "r": rtype}).fetchone()
        if exists:
            skipped += 1
            continue
        conn.execute(text(
            "INSERT INTO tag_relationships (source_tag_id, target_tag_id, relationship_type, weight, description) "
            "VALUES (:s, :t, :r, :w, :d)"
        ), {"s": src, "t": tgt, "r": rtype, "w": weight, "d": desc})
        inserted += 1

    conn.commit()
    print(f"   插入 {inserted} 条关系，跳过 {skipped} 条已存在")

    # 验证
    count = conn.execute(text("SELECT COUNT(*) FROM tag_relationships")).scalar()
    print(f"\n完成！tag_relationships 表共 {count} 条记录")

    SessionLocal.remove()
    conn.close()


if __name__ == "__main__":
    migrate()
