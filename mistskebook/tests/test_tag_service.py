"""TagService 单元测试"""

import pytest
from app.services.tag_service import TagService
from app.database import Tag, MistakeTag, Mistake, User


class TestTagCreate:
    """标签创建"""

    def test_create_tag(self, db, seed_user):
        svc = TagService(db)
        tag = svc.create_tag("动词短语", "knowledge_point", user_id=seed_user.id)
        assert tag.id is not None
        assert tag.name == "动词短语"
        assert tag.user_id == seed_user.id

    def test_create_system_tag(self, db):
        svc = TagService(db)
        tag = svc.create_tag("系统标签", "knowledge_point", user_id=None)
        assert tag.user_id is None

    def test_create_tag_with_parent(self, db, seed_user, seed_tags):
        svc = TagService(db)
        parent = seed_tags["system_parent"]
        tag = svc.create_tag("过去进行时", "knowledge_point", parent_id=parent.id, user_id=seed_user.id)
        assert tag.parent_id == parent.id

    def test_create_tag_duplicate_returns_existing(self, db, seed_tags):
        """同名系统标签已存在时返回已有"""
        svc = TagService(db)
        existing = seed_tags["system_parent"]  # "时态"
        tag = svc.create_tag("时态", "knowledge_point", user_id=None)
        assert tag.id == existing.id

    def test_create_tag_invalid_parent(self, db, seed_user):
        svc = TagService(db)
        with pytest.raises(ValueError, match="父标签不存在"):
            svc.create_tag("x", "custom", parent_id=99999, user_id=seed_user.id)


class TestTagQuery:
    """标签查询"""

    def test_get_tag_by_id(self, db, seed_tags):
        svc = TagService(db)
        tag = svc.get_tag_by_id(seed_tags["system_parent"].id)
        assert tag is not None
        assert tag.name == "时态"

    def test_get_tag_by_name(self, db, seed_tags):
        svc = TagService(db)
        tag = svc.get_tag_by_name("时态")
        assert tag is not None

    def test_get_tags_with_user_isolation(self, db, seed_user, seed_tags):
        """用户看到系统标签 + 自己的标签"""
        svc = TagService(db)
        # 创建一个真实的其他用户
        other_user = User(username="other", email="other@test.com", password_hash="fakehash")
        db.add(other_user)
        db.flush()
        other_tag = Tag(name="他人标签", type="custom", user_id=other_user.id)
        db.add(other_tag)
        db.flush()

        tags = svc.get_tags(user_id=seed_user.id)
        tag_ids = [t.id for t in tags]
        # 应包含系统标签
        assert seed_tags["system_parent"].id in tag_ids
        # 不应包含其他用户的标签
        assert other_tag.id not in tag_ids

    def test_get_tags_by_type(self, db, seed_tags):
        svc = TagService(db)
        tags = svc.get_tags(type="knowledge_point")
        assert all(t.type == "knowledge_point" for t in tags)

    def test_get_tag_tree(self, db, seed_tags):
        svc = TagService(db)
        tree = svc.get_tag_tree()
        # 树中应有父节点 "时态"
        parent_names = [node["name"] for node in tree]
        assert "时态" in parent_names
        # 父节点应有 children
        for node in tree:
            if node["name"] == "时态":
                child_names = [c["name"] for c in node["children"]]
                assert "一般现在时" in child_names

    def test_get_parent_tags(self, db, seed_tags):
        svc = TagService(db)
        parents = svc.get_parent_tags()
        # 只返回 parent_id=None 的标签
        assert all(t.parent_id is None for t in parents)


class TestTagUpdate:
    """标签更新"""

    def test_update_tag_name(self, db, seed_user):
        svc = TagService(db)
        tag = svc.create_tag("旧名字", "custom", user_id=seed_user.id)
        updated = svc.update_tag(tag.id, name="新名字", user_id=seed_user.id)
        assert updated.name == "新名字"

    def test_update_system_tag_rejected(self, db, seed_tags, seed_user):
        """普通用户不能修改系统标签"""
        svc = TagService(db)
        with pytest.raises(ValueError, match="系统标签不允许修改"):
            svc.update_tag(seed_tags["system_parent"].id, name="改名", user_id=seed_user.id)

    def test_update_other_user_tag_rejected(self, db, seed_user):
        """不能修改其他用户的标签"""
        svc = TagService(db)
        other_user = User(username="other2", email="other2@test.com", password_hash="fakehash")
        db.add(other_user)
        db.flush()
        other_tag = Tag(name="别人的", type="custom", user_id=other_user.id)
        db.add(other_tag)
        db.flush()
        with pytest.raises(ValueError, match="无权修改"):
            svc.update_tag(other_tag.id, name="改名", user_id=seed_user.id)

    def test_update_tag_self_parent_rejected(self, db, seed_user):
        """标签不能作为自身的父标签"""
        svc = TagService(db)
        tag = svc.create_tag("test", "custom", user_id=seed_user.id)
        with pytest.raises(ValueError, match="不能作为自身的父标签"):
            svc.update_tag(tag.id, parent_id=tag.id, user_id=seed_user.id)

    def test_update_tag_duplicate_name(self, db, seed_user):
        svc = TagService(db)
        svc.create_tag("已存在", "custom", user_id=seed_user.id)
        tag2 = svc.create_tag("待改名", "custom", user_id=seed_user.id)
        with pytest.raises(ValueError, match="标签名称已存在"):
            svc.update_tag(tag2.id, name="已存在", user_id=seed_user.id)


class TestTagDelete:
    """标签删除"""

    def test_delete_tag(self, db, seed_user):
        svc = TagService(db)
        tag = svc.create_tag("待删除", "custom", user_id=seed_user.id)
        result = svc.delete_tag(tag.id, user_id=seed_user.id)
        assert result is True
        assert svc.get_tag_by_id(tag.id) is None

    def test_delete_system_tag_rejected(self, db, seed_tags, seed_user):
        svc = TagService(db)
        with pytest.raises(ValueError, match="系统标签不允许删除"):
            svc.delete_tag(seed_tags["system_parent"].id, user_id=seed_user.id)

    def test_delete_tag_children_promoted(self, db, seed_user):
        """删除父标签后子标签提升为顶级"""
        svc = TagService(db)
        parent = svc.create_tag("父", "custom", user_id=seed_user.id)
        child = svc.create_tag("子", "custom", parent_id=parent.id, user_id=seed_user.id)
        svc.delete_tag(parent.id, user_id=seed_user.id)
        refreshed = svc.get_tag_by_id(child.id)
        assert refreshed.parent_id is None


class TestTagImport:
    """标签导入"""

    def test_import_tags(self, db, seed_user):
        svc = TagService(db)
        data = [
            {"name": "导入A", "type": "knowledge_point"},
            {"name": "导入B", "type": "error_reason"},
        ]
        tags = svc.import_tags(data, user_id=seed_user.id)
        assert len(tags) == 2
        assert all(t.user_id == seed_user.id for t in tags)


class TestTagStatistics:
    """标签统计"""

    def test_get_tag_statistics(self, db, seed_user, seed_mistake):
        svc = TagService(db)
        stats = svc.get_tag_statistics(seed_user.id)
        assert "type_statistics" in stats
        assert "top_tags" in stats


class TestTagToDict:
    """_tag_to_dict 辅助函数"""

    def test_system_tag_is_system_true(self, db, seed_tags):
        svc = TagService(db)
        d = svc._tag_to_dict(seed_tags["system_parent"])
        assert d["is_system"] is True

    def test_user_tag_is_system_false(self, db, seed_tags):
        svc = TagService(db)
        d = svc._tag_to_dict(seed_tags["user_tag"])
        assert d["is_system"] is False
