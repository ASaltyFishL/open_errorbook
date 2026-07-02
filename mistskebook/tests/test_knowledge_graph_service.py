"""KnowledgeGraphService 单元测试"""

import pytest
from app.services.knowledge_graph_service import KnowledgeGraphService
from app.database import Tag, Mistake, MistakeTag, LearningProgress


def _setup_graph_data(db, user_id):
    """辅助：创建足够触发个性化图谱的数据"""
    tag_parent = Tag(name="语法", type="knowledge_point", user_id=None)
    db.add(tag_parent)
    db.flush()

    tag_a = Tag(name="时态", type="knowledge_point", user_id=None, parent_id=tag_parent.id)
    tag_b = Tag(name="语态", type="knowledge_point", user_id=None, parent_id=tag_parent.id)
    tag_c = Tag(name="单项选择", type="question_type", user_id=None)
    db.add_all([tag_a, tag_b, tag_c])
    db.flush()

    mistakes = []
    for i in range(5):
        m = Mistake(
            user_id=user_id,
            question=f"Graph test Q{i}",
            correct_answer=f"A{i}",
            difficulty=3,
        )
        db.add(m)
        db.flush()
        # 让前 3 题关联 tag_a + tag_c，后 2 题关联 tag_b + tag_c（共现）
        if i < 3:
            db.add(MistakeTag(mistake_id=m.id, tag_id=tag_a.id))
        else:
            db.add(MistakeTag(mistake_id=m.id, tag_id=tag_b.id))
        db.add(MistakeTag(mistake_id=m.id, tag_id=tag_c.id))
        mistakes.append(m)

    db.flush()
    return {
        "parent": tag_parent,
        "tag_a": tag_a,
        "tag_b": tag_b,
        "tag_c": tag_c,
        "mistakes": mistakes,
    }


class TestPresetTree:
    """预置知识树（数据不足降级）"""

    def test_preset_tree_with_hint(self, db, seed_user):
        """错题 < 3 时返回预置树"""
        # 创建系统标签
        t = Tag(name="预置标签", type="knowledge_point", user_id=None)
        db.add(t)
        db.flush()

        svc = KnowledgeGraphService(db)
        result = svc.build_knowledge_graph(seed_user.id)
        assert result.get("is_preset") is True
        assert result.get("hint") is not None

    def test_preset_tree_empty(self, db, seed_user):
        """无系统标签时节点为空"""
        svc = KnowledgeGraphService(db)
        result = svc._build_preset_tree()
        assert result["nodes"] == []


class TestKnowledgeGraph:
    """个性化知识图谱"""

    def test_graph_structure(self, db, seed_user):
        data = _setup_graph_data(db, seed_user.id)
        svc = KnowledgeGraphService(db)
        result = svc.build_knowledge_graph(seed_user.id)

        assert "nodes" in result
        assert "links" in result
        assert "categories" in result
        assert result.get("is_preset") is not True  # 应该是个性化的

    def test_graph_has_type_nodes(self, db, seed_user):
        """图谱应包含分类层节点"""
        _setup_graph_data(db, seed_user.id)
        svc = KnowledgeGraphService(db)
        result = svc.build_knowledge_graph(seed_user.id)
        node_ids = [n["id"] for n in result["nodes"]]
        assert any(nid.startswith("type_") for nid in node_ids)

    def test_graph_has_tag_nodes(self, db, seed_user):
        """图谱应包含标签节点"""
        _setup_graph_data(db, seed_user.id)
        svc = KnowledgeGraphService(db)
        result = svc.build_knowledge_graph(seed_user.id)
        node_ids = [n["id"] for n in result["nodes"]]
        assert any(nid.startswith("tag_") for nid in node_ids)

    def test_graph_has_links(self, db, seed_user):
        """图谱应有层级边"""
        _setup_graph_data(db, seed_user.id)
        svc = KnowledgeGraphService(db)
        result = svc.build_knowledge_graph(seed_user.id)
        assert len(result["links"]) > 0

    def test_graph_node_has_mastery(self, db, seed_user):
        """节点应包含掌握度信息"""
        data = _setup_graph_data(db, seed_user.id)
        # 给 tag_a 创建学习进度
        progress = LearningProgress(
            user_id=seed_user.id,
            tag_id=data["tag_a"].id,
            mastery_level="熟悉",
            mastery_score=0.6,
            review_count=3,
        )
        db.add(progress)
        db.flush()

        svc = KnowledgeGraphService(db)
        result = svc.build_knowledge_graph(seed_user.id)
        tag_a_node = None
        for n in result["nodes"]:
            if n.get("tagId") == data["tag_a"].id:
                tag_a_node = n
                break
        assert tag_a_node is not None
        assert tag_a_node["masteryLevel"] == "熟悉"
        assert tag_a_node["reviewCount"] == 3


class TestKnowledgeStats:
    """知识图谱统计"""

    def test_get_stats(self, db, seed_user):
        _setup_graph_data(db, seed_user.id)
        svc = KnowledgeGraphService(db)
        stats = svc.get_knowledge_stats(seed_user.id)
        assert "total_tags" in stats
        assert "mastery_distribution" in stats
        assert "weak_tags" in stats
