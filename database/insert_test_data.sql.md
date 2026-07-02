-- =====================================================
-- 智能英语错题本系统 - 测试数据
-- 说明：用于系统功能测试，包含各种题型的英语错题
-- =====================================================

USE mistake_book;

-- =====================================================
-- 管理员账户（密码：admin123456）
-- =====================================================
INSERT IGNORE INTO admins (username, password_hash, is_active) VALUES
('admin', '$2b$12$UgDR5WfQqU42G5KfCw.IXeW4jxaU2ykwaCsxUXPnhxeujMEuixWDi', TRUE);

-- =====================================================
-- 测试错题数据（归属于 test 用户，user_id=1）
-- =====================================================

-- 选择题
INSERT INTO mistakes (user_id, question, options, correct_answer, user_wrong_answer, analysis, question_type, difficulty, source, is_archived) VALUES
(1, 
 'What _____ you doing when I called you yesterday?',
 '{"A": "are", "B": "were", "C": "was", "D": "is"}',
 'B',
 'A',
 '本题考查过去进行时的用法。when引导的时间状语从句用一般过去时，主句用过去进行时，表示"当...的时候，正在..."。主语是you，所以用were。',
 'choice', 2, 'manual', FALSE),

(1,
 'The book _____ I borrowed from the library is very interesting.',
 '{"A": "who", "B": "whom", "C": "which", "D": "what"}',
 'C',
 'A',
 '本题考查定语从句的关系代词。先行词是book（物），在从句中作宾语，应用which或that。who/whom用于指人。',
 'choice', 3, 'manual', FALSE),

(1,
 'She _____ to Beijing three times this year.',
 '{"A": "has gone", "B": "has been", "C": "went", "D": "goes"}',
 'B',
 'A',
 '本题考查现在完成时的用法。"this year"是现在完成时的标志词。has gone表示"去了还没回"，has been表示"去过（已返回）"，根据语境选B。',
 'choice', 2, 'manual', FALSE),

(1,
 'If it _____ tomorrow, we will stay at home.',
 '{"A": "rains", "B": "will rain", "C": "rained", "D": "is raining"}',
 'A',
 'B',
 '本题考查条件状语从句的时态。在if引导的条件状语从句中，用一般现在时表示将来，主句用一般将来时。',
 'choice', 3, 'manual', FALSE),

(1,
 'He is the only student _____ can speak French in our class.',
 '{"A": "which", "B": "whom", "C": "who", "D": "what"}',
 'C',
 'A',
 '本题考查定语从句。先行词是student（人），且前面有the only修饰，关系代词在从句中作主语，用who或that。',
 'choice', 4, 'manual', FALSE);

-- 语法填空题
INSERT INTO mistakes (user_id, question, options, correct_answer, user_wrong_answer, analysis, question_type, difficulty, source, is_archived) VALUES
(1,
 'The teacher asked us _____(think) about the question carefully.',
 NULL,
 'to think',
 'thinking',
 '本题考查ask sb to do sth的用法，意为"要求某人做某事"，后接不定式作宾语补足语。',
 'fill_blank', 2, 'manual', FALSE),

(1,
 'It is the most _____(excite) movie that I have ever seen.',
 NULL,
 'exciting',
 'excited',
 '本题考查-ing形容词和-ed形容词的区别。exciting修饰物，表示"令人兴奋的"；excited修饰人，表示"感到兴奋的"。',
 'fill_blank', 2, 'manual', FALSE),

(1,
 'The window _____(break) by the boy yesterday has been repaired.',
 NULL,
 'broken',
 'breaking',
 '本题考查过去分词作定语。window和break是被动关系，且动作已完成，所以用过去分词broken。',
 'fill_blank', 3, 'manual', FALSE);

-- 翻译题
INSERT INTO mistakes (user_id, question, options, correct_answer, user_wrong_answer, analysis, question_type, difficulty, source, is_archived) VALUES
(1,
 '将下列句子翻译成英语：直到他告诉我，我才知道真相。',
 NULL,
 'I didn''t know the truth until he told me. / It was not until he told me that I knew the truth.',
 'Until he told me, I knew the truth.',
 '本题考查not...until结构，意为"直到...才..."。注意该结构中主句要用否定形式。也可用强调句型It was not until...that...。',
 'translation', 4, 'manual', FALSE),

(1,
 '将下列句子翻译成英语：无论发生什么，我们都不会放弃。',
 NULL,
 'Whatever happens, we will never give up. / No matter what happens, we won''t give up.',
 'Whatever happen, we will not give up.',
 '本题考查让步状语从句。whatever/no matter what意为"无论什么"。注意从句中主语是三单，谓语动词要变形。',
 'translation', 3, 'manual', FALSE);

-- =====================================================
-- 错题-标签关联
-- =====================================================
INSERT INTO mistake_tags (mistake_id, tag_id) VALUES
-- 第1题（过去进行时）：时态 + 单项选择
(1, 1), (1, 15),
-- 第2题（定语从句）：从句 + 单项选择
(2, 3), (2, 15),
-- 第3题（现在完成时）：时态 + 单项选择 + 概念混淆
(3, 1), (3, 15), (3, 23),
-- 第4题（条件状语从句）：从句 + 单项选择 + 知识遗忘
(4, 3), (4, 15), (4, 24),
-- 第5题（定语从句）：从句 + 单项选择
(5, 3), (5, 15),
-- 第6题（非谓语动词）：非谓语动词 + 语法填空
(6, 4), (6, 18),
-- 第7题（形容词）：形容词副词 + 语法填空 + 概念混淆
(7, 10), (7, 18), (7, 23),
-- 第8题（非谓语动词）：非谓语动词 + 语法填空
(8, 4), (8, 18),
-- 第9题（not until句型）：从句 + 翻译
(9, 3), (9, 21),
-- 第10题（让步状语从句）：从句 + 翻译 + 粗心大意
(10, 3), (10, 21), (10, 22);

-- =====================================================
-- 学习记录（模拟练习历史）
-- =====================================================
INSERT INTO learning_records (user_id, mistake_id, is_correct, user_answer, score, time_spent) VALUES
-- 错题1的练习记录
(1, 1, FALSE, 'A', NULL, 15),
(1, 1, TRUE, 'B', NULL, 12),
-- 错题2的练习记录
(1, 2, FALSE, 'A', NULL, 20),
(1, 2, TRUE, 'C', NULL, 18),
-- 错题3的练习记录
(1, 3, TRUE, 'B', NULL, 10),
-- 错题4的练习记录
(1, 4, FALSE, 'B', NULL, 25),
(1, 4, TRUE, 'A', NULL, 20),
-- 错题5的练习记录
(1, 5, FALSE, 'A', NULL, 30),
-- 错题6的练习记录
(1, 6, TRUE, 'to think', NULL, 15),
-- 错题9的练习记录（翻译题，自评分）
(1, 9, FALSE, 'Until he told me, I knew the truth.', 40, 120),
(1, 9, TRUE, 'I didn''t know the truth until he told me.', 90, 100);

-- =====================================================
-- 学习进度（按知识点统计）
-- =====================================================
INSERT INTO learning_progress (user_id, tag_id, mastery_level, mastery_score, review_count, correct_count, last_reviewed_at) VALUES
-- 时态
(1, 1, '熟悉', 0.70, 4, 3, NOW()),
-- 从句
(1, 3, '熟悉', 0.55, 6, 3, NOW()),
-- 非谓语动词
(1, 4, '掌握', 0.85, 2, 2, NOW()),
-- 形容词副词
(1, 10, '陌生', 0.30, 1, 0, NOW()),
-- 单项选择题型
(1, 15, '熟悉', 0.65, 5, 3, NOW()),
-- 语法填空题型
(1, 18, '熟悉', 0.60, 3, 2, NOW()),
-- 翻译题型
(1, 21, '陌生', 0.40, 2, 1, NOW()),
-- 粗心大意（错因）
(1, 22, '陌生', 0.20, 1, 0, NOW()),
-- 概念混淆（错因）
(1, 23, '陌生', 0.25, 2, 0, NOW()),
-- 知识遗忘（错因）
(1, 24, '陌生', 0.30, 1, 0, NOW());

-- =====================================================
-- 测试数据说明
-- =====================================================
-- 
-- 错题分布：
--   选择题：5道 (choice)
--   语法填空：3道 (fill_blank)
--   翻译题：2道 (translation)
--
-- 知识点覆盖：
--   时态（过去进行时、现在完成时）
--   从句（定语从句、条件状语从句、让步状语从句）
--   非谓语动词
--   形容词副词
--
-- 本文件当前只写入独立管理员账户 `admin`（密码 `admin123456`）。
-- 错题、学习记录、学习进度默认引用 user_id=1，需保证 users 表中已存在对应测试用户。
--
-- =====================================================
