-- =====================================================
-- 迁移脚本：标签表添加树状结构支持
-- 执行时间：2026-02-27
-- 说明：为 tags 表添加 parent_id 字段，将现有扁平标签重组为树状层级
-- =====================================================

-- 1. 添加 parent_id 列
ALTER TABLE tags ADD COLUMN parent_id INT DEFAULT NULL COMMENT '父标签ID（NULL=顶级标签，实现树状结构）' AFTER user_id;
ALTER TABLE tags ADD INDEX idx_parent_id (parent_id);
ALTER TABLE tags ADD CONSTRAINT fk_tags_parent FOREIGN KEY (parent_id) REFERENCES tags(id) ON DELETE SET NULL;

-- 2. 插入一级分类父标签
INSERT INTO tags (name, type, user_id, parent_id) VALUES
    ('词法', 'knowledge_point', NULL, NULL),
    ('句法', 'knowledge_point', NULL, NULL),
    ('词汇应用', 'knowledge_point', NULL, NULL);

-- 3. 将现有知识点标签挂到父标签下
-- 获取刚插入的父标签ID（假设按顺序插入）
SET @ciFA_id = (SELECT id FROM tags WHERE name = '词法' AND parent_id IS NULL AND user_id IS NULL LIMIT 1);
SET @juFA_id = (SELECT id FROM tags WHERE name = '句法' AND parent_id IS NULL AND user_id IS NULL LIMIT 1);
SET @ciHUI_id = (SELECT id FROM tags WHERE name = '词汇应用' AND parent_id IS NULL AND user_id IS NULL LIMIT 1);

-- 词法类
UPDATE tags SET parent_id = @ciFA_id WHERE name IN ('名词', '代词', '冠词', '介词', '形容词副词', '情态动词') AND type = 'knowledge_point' AND user_id IS NULL;

-- 句法类
UPDATE tags SET parent_id = @juFA_id WHERE name IN ('时态', '语态', '从句', '非谓语动词', '虚拟语气') AND type = 'knowledge_point' AND user_id IS NULL;

-- 词汇应用类
UPDATE tags SET parent_id = @ciHUI_id WHERE name IN ('动词短语', '词汇辨析', '固定搭配') AND type = 'knowledge_point' AND user_id IS NULL;

-- =====================================================
-- 验证
-- =====================================================
-- SELECT t.id, t.name, t.type, t.parent_id, p.name AS parent_name
-- FROM tags t LEFT JOIN tags p ON t.parent_id = p.id
-- ORDER BY COALESCE(t.parent_id, t.id), t.parent_id IS NOT NULL, t.id;
