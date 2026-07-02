"""迁移脚本：为 tags 表添加 parent_id 列实现树状结构"""
from app.database import engine
from sqlalchemy import text, inspect

def migrate():
    insp = inspect(engine)
    columns = [c['name'] for c in insp.get_columns('tags')]
    print('Current columns:', columns)
    
    if 'parent_id' in columns:
        print('parent_id column already exists, skipping ALTER.')
    else:
        with engine.connect() as conn:
            conn.execute(text("ALTER TABLE tags ADD COLUMN parent_id INT DEFAULT NULL AFTER user_id"))
            conn.execute(text("ALTER TABLE tags ADD INDEX idx_parent_id (parent_id)"))
            conn.execute(text("ALTER TABLE tags ADD CONSTRAINT fk_tags_parent FOREIGN KEY (parent_id) REFERENCES tags(id) ON DELETE SET NULL"))
            conn.commit()
        print('Added parent_id column.')

    # 检查是否已有父标签
    with engine.connect() as conn:
        result = conn.execute(text("SELECT id FROM tags WHERE name = '词法' AND parent_id IS NULL AND user_id IS NULL LIMIT 1"))
        row = result.fetchone()
        if row:
            print('Parent tags already exist, skipping INSERT.')
            return

    # 插入一级分类父标签
    with engine.connect() as conn:
        conn.execute(text("INSERT INTO tags (name, type, user_id, parent_id) VALUES ('词法', 'knowledge_point', NULL, NULL)"))
        conn.execute(text("INSERT INTO tags (name, type, user_id, parent_id) VALUES ('句法', 'knowledge_point', NULL, NULL)"))
        conn.execute(text("INSERT INTO tags (name, type, user_id, parent_id) VALUES ('词汇应用', 'knowledge_point', NULL, NULL)"))
        conn.commit()
    print('Inserted parent tags.')

    # 将现有子标签挂到父标签下
    with engine.connect() as conn:
        cifa = conn.execute(text("SELECT id FROM tags WHERE name = '词法' AND parent_id IS NULL AND user_id IS NULL LIMIT 1")).fetchone()
        jufa = conn.execute(text("SELECT id FROM tags WHERE name = '句法' AND parent_id IS NULL AND user_id IS NULL LIMIT 1")).fetchone()
        cihui = conn.execute(text("SELECT id FROM tags WHERE name = '词汇应用' AND parent_id IS NULL AND user_id IS NULL LIMIT 1")).fetchone()

        if cifa:
            conn.execute(text("UPDATE tags SET parent_id = :pid WHERE name IN ('名词','代词','冠词','介词','形容词副词','情态动词') AND type = 'knowledge_point' AND user_id IS NULL"), {"pid": cifa[0]})
        if jufa:
            conn.execute(text("UPDATE tags SET parent_id = :pid WHERE name IN ('时态','语态','从句','非谓语动词','虚拟语气') AND type = 'knowledge_point' AND user_id IS NULL"), {"pid": jufa[0]})
        if cihui:
            conn.execute(text("UPDATE tags SET parent_id = :pid WHERE name IN ('动词短语','词汇辨析','固定搭配') AND type = 'knowledge_point' AND user_id IS NULL"), {"pid": cihui[0]})
        conn.commit()
    print('Updated child tags with parent_id.')
    print('Migration complete!')

if __name__ == '__main__':
    migrate()
