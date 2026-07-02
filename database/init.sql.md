-- =====================================================
-- 智能英语错题本系统 - 数据库初始化脚本
-- 创建日期：2026-02-20
-- 字符集：utf8mb4
-- 说明：专为英语学科设计，支持多种题型和个性化标签
-- =====================================================

-- 创建数据库
CREATE DATABASE IF NOT EXISTS mistake_book 
    DEFAULT CHARACTER SET utf8mb4 
    COLLATE utf8mb4_general_ci;

USE mistake_book;

-- =====================================================
-- 1. 用户表
-- =====================================================
DROP TABLE IF EXISTS tag_relationships;
DROP TABLE IF EXISTS password_reset_requests;
DROP TABLE IF EXISTS learning_records;
DROP TABLE IF EXISTS practice_sessions;
DROP TABLE IF EXISTS learning_progress;
DROP TABLE IF EXISTS mistake_tags;
DROP TABLE IF EXISTS mistakes;
DROP TABLE IF EXISTS tags;
DROP TABLE IF EXISTS api_configs;
DROP TABLE IF EXISTS user_recommendation_weights;
DROP TABLE IF EXISTS system_config;
DROP TABLE IF EXISTS users;
DROP TABLE IF EXISTS admins;

CREATE TABLE users (
    id INT PRIMARY KEY AUTO_INCREMENT COMMENT '用户ID',
    username VARCHAR(50) NOT NULL UNIQUE COMMENT '用户名',
    email VARCHAR(100) NOT NULL UNIQUE COMMENT '邮箱',
    password_hash VARCHAR(255) NOT NULL COMMENT '密码哈希(bcrypt)',
    role VARCHAR(20) NOT NULL DEFAULT 'user' COMMENT '角色（user）',
    is_active BOOLEAN NOT NULL DEFAULT TRUE COMMENT '是否启用',
    nickname VARCHAR(50) COMMENT '昵称',
    grade VARCHAR(20) COMMENT '年级（如：高一、高二、高三）',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '注册时间',
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    
    INDEX idx_username (username),
    INDEX idx_email (email)
) ENGINE=InnoDB COMMENT='用户表';

-- =====================================================
-- 2. 管理员表（独立存储，与用户完全隔离）
-- =====================================================
CREATE TABLE admins (
    id INT PRIMARY KEY AUTO_INCREMENT COMMENT '管理员ID',
    username VARCHAR(50) NOT NULL UNIQUE COMMENT '管理员账号',
    password_hash VARCHAR(255) NOT NULL COMMENT '密码哈希(bcrypt)',
    is_active BOOLEAN NOT NULL DEFAULT TRUE COMMENT '是否启用',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',

    INDEX idx_admin_username (username)
) ENGINE=InnoDB COMMENT='管理员表（独立，不与用户共享）';

-- =====================================================
-- 2.3 密码重置申请表
-- =====================================================
CREATE TABLE password_reset_requests (
    id INT PRIMARY KEY AUTO_INCREMENT COMMENT '申请ID',
    user_id INT NOT NULL COMMENT '用户ID',
    account VARCHAR(100) NOT NULL COMMENT '提交的账号或邮箱',
    reason VARCHAR(255) DEFAULT NULL COMMENT '申请原因',
    status ENUM('pending', 'approved', 'rejected') NOT NULL DEFAULT 'pending' COMMENT '状态',
    reviewed_by INT DEFAULT NULL COMMENT '审批管理员ID',
    review_note VARCHAR(255) DEFAULT NULL COMMENT '审批备注',
    requested_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '申请时间',
    reviewed_at DATETIME DEFAULT NULL COMMENT '审批时间',

    INDEX idx_prr_user_id (user_id),
    INDEX idx_prr_status (status),
    INDEX idx_prr_reviewed_by (reviewed_by),

    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (reviewed_by) REFERENCES admins(id) ON DELETE SET NULL
) ENGINE=InnoDB COMMENT='密码重置申请表';

（支持系统预设和用户自定义）
-- =====================================================
CREATE TABLE tags (
    id INT PRIMARY KEY AUTO_INCREMENT COMMENT '标签ID',
    name VARCHAR(50) NOT NULL COMMENT '标签名称',
    type ENUM('knowledge_point', 'question_type', 'error_reason', 'custom') 
        NOT NULL DEFAULT 'custom' COMMENT '标签类型',
    user_id INT DEFAULT NULL COMMENT '所属用户ID（NULL=系统预设，供所有用户使用）',
    parent_id INT DEFAULT NULL COMMENT '父标签ID（NULL=顶级标签，实现树状结构）',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    
    -- 同一用户下标签名唯一（系统标签全局唯一）
    UNIQUE KEY uk_user_tag_name (user_id, name),
    INDEX idx_type (type),
    INDEX idx_user_id (user_id),
    INDEX idx_parent_id (parent_id),
    
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (parent_id) REFERENCES tags(id) ON DELETE SET NULL
) ENGINE=InnoDB COMMENT='标签表（知识点/题型/错因/自定义，支持树状层级）';

-- =====================================================
-- 2.5 标签关系表（先修/易混淆/关联）
-- =====================================================
CREATE TABLE tag_relationships (
    id INT PRIMARY KEY AUTO_INCREMENT COMMENT '关系ID',
    source_tag_id INT NOT NULL COMMENT '源标签ID',
    target_tag_id INT NOT NULL COMMENT '目标标签ID',
    relationship_type ENUM('prerequisite', 'confusable', 'related') NOT NULL COMMENT '关系类型',
    weight FLOAT DEFAULT 1.0 COMMENT '关系强度(0-1)',
    description VARCHAR(200) DEFAULT NULL COMMENT '关系说明',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',

    UNIQUE KEY uk_tag_relationship (source_tag_id, target_tag_id, relationship_type),
    INDEX idx_source (source_tag_id),
    INDEX idx_target (target_tag_id),
    INDEX idx_type (relationship_type),

    FOREIGN KEY (source_tag_id) REFERENCES tags(id) ON DELETE CASCADE,
    FOREIGN KEY (target_tag_id) REFERENCES tags(id) ON DELETE CASCADE
) ENGINE=InnoDB COMMENT='标签关系表（先修/易混淆/关联）';

-- =====================================================
-- 3. 错题表（核心表）
-- =====================================================
CREATE TABLE mistakes (
    id INT PRIMARY KEY AUTO_INCREMENT COMMENT '错题ID',
    user_id INT NOT NULL COMMENT '所属用户',
    
    -- 题目内容
    question TEXT NOT NULL COMMENT '题目内容',
    options JSON DEFAULT NULL COMMENT '选择题选项，如：{"A":"apple","B":"banana","C":"orange","D":"grape"}',
    correct_answer TEXT NOT NULL COMMENT '正确答案',
    user_wrong_answer TEXT DEFAULT NULL COMMENT '用户当时的错误答案',
    analysis TEXT DEFAULT NULL COMMENT '题目解析',
    
    -- 题目属性
    question_type ENUM('choice', 'fill_blank', 'translation', 'writing', 'other') 
        NOT NULL DEFAULT 'other' COMMENT '题型',
    difficulty TINYINT NOT NULL DEFAULT 3 COMMENT '难度(1-5)',
    source ENUM('ocr', 'manual') NOT NULL DEFAULT 'manual' COMMENT '录入方式',
    image_path VARCHAR(500) DEFAULT NULL COMMENT 'OCR原始图片路径',
    
    -- 状态
    is_archived BOOLEAN DEFAULT FALSE COMMENT '是否已归档（掌握后归档）',
    is_deleted BOOLEAN NOT NULL DEFAULT FALSE COMMENT '是否逻辑删除',
    deleted_at DATETIME DEFAULT NULL COMMENT '逻辑删除时间',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '录入时间',
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    
    INDEX idx_user_id (user_id),
    INDEX idx_question_type (question_type),
    INDEX idx_difficulty (difficulty),
    INDEX idx_is_archived (is_archived),
    INDEX idx_is_deleted (is_deleted),
    INDEX idx_created_at (created_at),
    
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB COMMENT='错题表';

-- =====================================================
-- 4. 错题-标签关联表
-- =====================================================
CREATE TABLE mistake_tags (
    id INT PRIMARY KEY AUTO_INCREMENT COMMENT '关联ID',
    mistake_id INT NOT NULL COMMENT '错题ID',
    tag_id INT NOT NULL COMMENT '标签ID',
    
    UNIQUE KEY uk_mistake_tag (mistake_id, tag_id),
    INDEX idx_mistake_id (mistake_id),
    INDEX idx_tag_id (tag_id),
    
    FOREIGN KEY (mistake_id) REFERENCES mistakes(id) ON DELETE CASCADE,
    FOREIGN KEY (tag_id) REFERENCES tags(id) ON DELETE CASCADE
) ENGINE=InnoDB COMMENT='错题-标签关联表';

-- =====================================================
-- 5. 学习进度表（按知识点跟踪掌握程度）
-- =====================================================
CREATE TABLE learning_progress (
    id INT PRIMARY KEY AUTO_INCREMENT COMMENT '进度ID',
    user_id INT NOT NULL COMMENT '用户ID',
    tag_id INT NOT NULL COMMENT '知识点标签ID',
    
    mastery_level ENUM('陌生', '熟悉', '掌握') NOT NULL DEFAULT '陌生' COMMENT '掌握等级',
    mastery_score DECIMAL(3,2) NOT NULL DEFAULT 0.00 COMMENT '掌握分数(0.00-1.00)',
    review_count INT NOT NULL DEFAULT 0 COMMENT '复习次数',
    correct_count INT NOT NULL DEFAULT 0 COMMENT '答对次数',
    last_reviewed_at DATETIME DEFAULT NULL COMMENT '最后复习时间',
    
    UNIQUE KEY uk_user_tag (user_id, tag_id),
    INDEX idx_user_id (user_id),
    INDEX idx_tag_id (tag_id),
    INDEX idx_mastery_level (mastery_level),
    
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (tag_id) REFERENCES tags(id) ON DELETE CASCADE
) ENGINE=InnoDB COMMENT='学习进度表（按知识点）';

-- =====================================================
-- 6. 练习场次表（将多条学习记录归集为一次练习）
-- =====================================================
CREATE TABLE practice_sessions (
    id INT PRIMARY KEY AUTO_INCREMENT COMMENT '场次ID',
    user_id INT NOT NULL COMMENT '用户ID',
    
    -- 场次基本信息
    title VARCHAR(100) DEFAULT NULL COMMENT '练习标题（如：每日练习、时态专项）',
    practice_type ENUM('daily', 'review', 'weakness', 'custom') NOT NULL DEFAULT 'daily' 
        COMMENT '练习类型：daily=每日推荐/review=复习/weakness=薄弱点/custom=自选',
    
    -- 时间信息
    start_time DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '开始时间',
    end_time DATETIME DEFAULT NULL COMMENT '结束时间',
    
    -- 统计信息
    total_count INT NOT NULL DEFAULT 0 COMMENT '总题数',
    correct_count INT NOT NULL DEFAULT 0 COMMENT '正确数',
    total_time_spent INT DEFAULT NULL COMMENT '总耗时（秒）',
    
    -- 状态
    status ENUM('in_progress', 'completed', 'abandoned') NOT NULL DEFAULT 'in_progress' 
        COMMENT '状态：in_progress=进行中/completed=已完成/abandoned=已放弃',
    
    INDEX idx_user_id (user_id),
    INDEX idx_practice_type (practice_type),
    INDEX idx_status (status),
    INDEX idx_start_time (start_time),
    
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB COMMENT='练习场次表';

-- =====================================================
-- 7. 学习记录表（每次练习的详细记录）
-- =====================================================
CREATE TABLE learning_records (
    id INT PRIMARY KEY AUTO_INCREMENT COMMENT '记录ID',
    user_id INT NOT NULL COMMENT '用户ID',
    mistake_id INT NOT NULL COMMENT '错题ID',
    session_id INT DEFAULT NULL COMMENT '所属练习场次ID（可为NULL表示单独练习）',
    
    attempt_date DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '答题时间',
    is_correct BOOLEAN DEFAULT FALSE COMMENT '是否正确',
    user_answer TEXT DEFAULT NULL COMMENT '本次作答内容',
    score TINYINT DEFAULT NULL COMMENT '得分(0-100)，主观题自评用',
    time_spent INT DEFAULT NULL COMMENT '答题耗时（秒）',
    
    INDEX idx_user_id (user_id),
    INDEX idx_mistake_id (mistake_id),
    INDEX idx_session_id (session_id),
    INDEX idx_attempt_date (attempt_date),
    
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (mistake_id) REFERENCES mistakes(id) ON DELETE CASCADE,
    FOREIGN KEY (session_id) REFERENCES practice_sessions(id) ON DELETE SET NULL
) ENGINE=InnoDB COMMENT='学习记录表';

-- =====================================================
-- 8. 系统配置表
-- =====================================================
CREATE TABLE system_config (
    id INT PRIMARY KEY AUTO_INCREMENT COMMENT '配置ID',
    config_key VARCHAR(100) NOT NULL UNIQUE COMMENT '配置键',
    config_value TEXT DEFAULT NULL COMMENT '配置值',
    description VARCHAR(255) DEFAULT NULL COMMENT '配置说明',
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    
    INDEX idx_config_key (config_key)
) ENGINE=InnoDB COMMENT='系统配置表';

-- =====================================================
-- 9. 用户推荐权重表（每个用户独立配置）
-- =====================================================
CREATE TABLE user_recommendation_weights (
    id INT PRIMARY KEY AUTO_INCREMENT COMMENT 'ID',
    user_id INT NOT NULL UNIQUE COMMENT '所属用户',
    weights JSON NOT NULL COMMENT '推荐算法权重 JSON',
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',

    INDEX idx_user_id (user_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB COMMENT='用户推荐算法权重配置表';

-- =====================================================
-- 10. API配置表（用户级别的API密钥管理）
-- =====================================================
CREATE TABLE api_configs (
    id INT PRIMARY KEY AUTO_INCREMENT COMMENT '配置ID',
    user_id INT NOT NULL COMMENT '所属用户',
    
    config_name VARCHAR(100) NOT NULL COMMENT '配置名称（用户自定义，如：我的百度OCR）',
    provider_type ENUM('ocr', 'ai') NOT NULL COMMENT '服务类型：ocr=文字识别, ai=AI智能',
    provider VARCHAR(50) NOT NULL COMMENT '服务提供商标识：baidu/aliyun/doubao',
    
    -- API密钥信息（JSON存储，不同提供商字段不同）
    -- 百度: {"api_key": "xxx", "secret_key": "xxx"}
    -- 阿里云: {"access_key_id": "xxx", "access_key_secret": "xxx"}
    -- 豆包: {"api_key": "xxx", "model": "doubao-xxx"}
    config_data JSON NOT NULL COMMENT 'API密钥和参数（JSON格式）',
    
    is_active BOOLEAN DEFAULT FALSE COMMENT '是否为当前激活配置（同类型同用户仅一个激活）',
    is_valid BOOLEAN DEFAULT NULL COMMENT '密钥是否验证通过（NULL=未验证）',
    last_tested_at DATETIME DEFAULT NULL COMMENT '最后测试时间',
    
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    
    INDEX idx_user_id (user_id),
    INDEX idx_provider_type (provider_type),
    INDEX idx_provider (provider),
    INDEX idx_is_active (is_active),
    
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB COMMENT='API配置表（用户自定义API密钥）';

-- =====================================================
-- 初始化数据：系统预设标签
-- =====================================================

-- 知识点标签（英语语法核心 - 树状结构）
-- 一级分类标签（父标签）
INSERT INTO tags (id, name, type, user_id, parent_id) VALUES
    (1, '词法', 'knowledge_point', NULL, NULL),
    (2, '句法', 'knowledge_point', NULL, NULL),
    (3, '词汇应用', 'knowledge_point', NULL, NULL);

-- 二级知识点标签（子标签）
INSERT INTO tags (id, name, type, user_id, parent_id) VALUES
    (4, '名词', 'knowledge_point', NULL, 1),
    (5, '代词', 'knowledge_point', NULL, 1),
    (6, '冠词', 'knowledge_point', NULL, 1),
    (7, '介词', 'knowledge_point', NULL, 1),
    (8, '形容词副词', 'knowledge_point', NULL, 1),
    (9, '情态动词', 'knowledge_point', NULL, 1),
    (10, '时态', 'knowledge_point', NULL, 2),
    (11, '语态', 'knowledge_point', NULL, 2),
    (12, '从句', 'knowledge_point', NULL, 2),
    (13, '非谓语动词', 'knowledge_point', NULL, 2),
    (14, '虚拟语气', 'knowledge_point', NULL, 2),
    (15, '动词短语', 'knowledge_point', NULL, 3),
    (16, '词汇辨析', 'knowledge_point', NULL, 3),
    (17, '固定搭配', 'knowledge_point', NULL, 3);

-- 题型标签（一级）
INSERT INTO tags (id, name, type, user_id, parent_id) VALUES
    (18, '单项选择', 'question_type', NULL, NULL),
    (19, '完形填空', 'question_type', NULL, NULL),
    (20, '阅读理解', 'question_type', NULL, NULL),
    (21, '语法填空', 'question_type', NULL, NULL),
    (22, '短文改错', 'question_type', NULL, NULL),
    (23, '书面表达', 'question_type', NULL, NULL),
    (24, '翻译', 'question_type', NULL, NULL);

-- 错因标签（一级）
INSERT INTO tags (id, name, type, user_id, parent_id) VALUES
    (25, '粗心大意', 'error_reason', NULL, NULL),
    (26, '概念混淆', 'error_reason', NULL, NULL),
    (27, '知识遗忘', 'error_reason', NULL, NULL),
    (28, '理解偏差', 'error_reason', NULL, NULL),
    (29, '审题不清', 'error_reason', NULL, NULL),
    (30, '时间不足', 'error_reason', NULL, NULL);

-- =====================================================
-- 初始化数据：标签关系（先修/易混淆/关联）
-- =====================================================

-- prerequisite（先修）：source 是 target 的基础
INSERT INTO tag_relationships (source_tag_id, target_tag_id, relationship_type, weight, description) VALUES
    (10, 14, 'prerequisite', 1.0, '理解时态才能学好虚拟语气'),
    (10, 11, 'prerequisite', 1.0, '时态是语态变化的基础'),
    (4,  6,  'prerequisite', 0.8, '理解名词才能正确使用冠词'),
    (5,  12, 'prerequisite', 0.8, '关系代词是从句的引导词'),
    (7,  15, 'prerequisite', 0.9, '介词搭配是动词短语的核心'),
    (7,  17, 'prerequisite', 0.8, '介词是很多固定搭配的组成部分'),
    (12, 13, 'prerequisite', 0.9, '从句简化为非谓语结构'),
    (8,  16, 'prerequisite', 0.7, '词性理解是词汇辨析的基础'),
    (4,  5,  'prerequisite', 0.6, '代词替代名词，需先理解名词');

-- confusable（易混淆）：双向存储
INSERT INTO tag_relationships (source_tag_id, target_tag_id, relationship_type, weight, description) VALUES
    (10, 11, 'confusable', 1.0, '时态和语态变形容易混淆'),
    (11, 10, 'confusable', 1.0, '语态和时态变形容易混淆'),
    (12, 13, 'confusable', 1.0, '定语从句和非谓语修饰容易混淆'),
    (13, 12, 'confusable', 1.0, '非谓语和定语从句修饰容易混淆'),
    (8,  7,  'confusable', 0.7, '修饰语角色容易混淆'),
    (7,  8,  'confusable', 0.7, '介词和形容词副词修饰容易混淆'),
    (15, 17, 'confusable', 0.8, '动词短语和固定搭配边界模糊'),
    (17, 15, 'confusable', 0.8, '固定搭配和动词短语边界模糊'),
    (16, 17, 'confusable', 0.8, '近义词辨析和固定搭配容易混用'),
    (17, 16, 'confusable', 0.8, '固定搭配和近义词辨析容易混用');

-- related（关联）：双向存储，经常一起出错
INSERT INTO tag_relationships (source_tag_id, target_tag_id, relationship_type, weight, description) VALUES
    (6,  4,  'related', 0.9, '冠词必须搭配名词使用'),
    (4,  6,  'related', 0.9, '名词常涉及冠词选择'),
    (14, 12, 'related', 0.9, '虚拟语气常出现在条件从句中'),
    (12, 14, 'related', 0.9, '条件从句中常用虚拟语气'),
    (9,  14, 'related', 0.8, '情态动词在虚拟语气中有特殊用法'),
    (14, 9,  'related', 0.8, '虚拟语气中常用情态动词'),
    (9,  10, 'related', 0.7, '情态动词有时态变化'),
    (10, 9,  'related', 0.7, '时态涉及情态动词的形式'),
    (5,  4,  'related', 0.7, '代词与名词形成指代关系'),
    (4,  5,  'related', 0.7, '名词常被代词替代'),
    (8,  16, 'related', 0.7, '词性区分和词义辨析关联'),
    (16, 8,  'related', 0.7, '词汇辨析常涉及词性区分');

-- =====================================================
-- 初始化数据：系统配置
-- =====================================================
INSERT INTO system_config (config_key, config_value, description) VALUES
    ('system.name', '智能英语错题本', '系统名称'),
    ('system.version', '1.0.0', '系统版本'),
    ('recommendation.weight.knowledge_frequency', '0.25', '推荐权重-知识点错题频率'),
    ('recommendation.weight.error_severity', '0.20', '推荐权重-错因严重度'),
    ('recommendation.weight.review_interval', '0.25', '推荐权重-复习间隔'),
    ('recommendation.weight.question_repetition', '0.15', '推荐权重-题型重复率'),
    ('recommendation.weight.mastery_level', '0.15', '推荐权重-掌握程度');

-- =====================================================
-- 测试用户（密码：123456）
-- =====================================================
INSERT INTO users (username, email, password_hash, nickname, grade) VALUES
    ('test', 'test@example.com', '$2b$12$gFgu30ZIOGaQVnTTaDh/iufTnJID3PkmcyhYsZmLc4Fss/w/qd4ka', '测试用户', '高一'),
    ('student', 'student@example.com', '$2b$12$gFgu30ZIOGaQVnTTaDh/iufTnJID3PkmcyhYsZmLc4Fss/w/qd4ka', '学生小明', '高二'),
    ('admin', 'admin@example.com', '$2b$12$gFgu30ZIOGaQVnTTaDh/iufTnJID3PkmcyhYsZmLc4Fss/w/qd4ka', '管理员', '高三');

-- =====================================================
-- 数据库架构设计说明
-- =====================================================
-- 
-- 【设计原则】
-- 1. 英语专用：移除通用 category 字段，题型通过 tags 管理
-- 2. 题型支持：choice(选择)/fill_blank(填空)/translation(翻译)/writing(写作)/other
-- 3. 标签分层：系统预设(user_id=NULL) + 用户自定义(user_id=具体用户)
-- 4. 学习闭环：错题录入 → 标签关联 → 练习答题 → 进度更新
--
-- 【表关系】
-- users 1:N mistakes      (用户的错题)
-- users 1:N tags          (用户的自定义标签)
-- mistakes N:M tags       (通过 mistake_tags 关联)
-- users 1:N learning_progress   (用户的知识点掌握度)
-- users 1:N learning_records    (用户的练习记录)
-- mistakes 1:N learning_records (错题的练习历史)
--
-- 【字段说明】
-- mistakes.options: 选择题专用，JSON格式存储 A/B/C/D 选项
-- mistakes.user_wrong_answer: 记录用户当初的错误答案，便于回顾
-- mistakes.source: 录入来源，ocr=图片识别，manual=手动输入
-- learning_progress: 按知识点(tag_id)跟踪，非按错题
-- learning_records.score: 主观题(writing/translation)自评打分用
--
-- =====================================================
