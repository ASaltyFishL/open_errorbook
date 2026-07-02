"""MistakeService 单元测试"""

import pytest
from unittest.mock import patch
from app.services.mistake_service import MistakeService
from app.database import Mistake, MistakeTag, Tag, LearningRecord, PracticeSession


class TestMistakeCreate:
    """错题创建"""

    def test_create_mistake_basic(self, db, seed_user):
        svc = MistakeService(db)
        m = svc.create_mistake(
            user_id=seed_user.id,
            question="What is 1+1?",
            correct_answer="2",
        )
        assert m.id is not None
        assert m.user_id == seed_user.id
        assert m.source == "manual"
        assert m.difficulty == 3  # 默认值

    def test_create_mistake_with_tags(self, db, seed_user):
        svc = MistakeService(db)
        m = svc.create_mistake(
            user_id=seed_user.id,
            question="She ____ to school every day.",
            correct_answer="goes",
            tags=["时态", "新标签"],
        )
        # 应有 2 个标签关联
        tag_count = db.query(MistakeTag).filter(MistakeTag.mistake_id == m.id).count()
        assert tag_count == 2

    def test_create_mistake_full_fields(self, db, seed_user):
        svc = MistakeService(db)
        m = svc.create_mistake(
            user_id=seed_user.id,
            question="Choose the correct answer.",
            correct_answer="A",
            analysis="本题考查时态",
            options={"A": "goes", "B": "go", "C": "going", "D": "gone"},
            user_wrong_answer="B",
            difficulty=4,
            source="ocr",
        )
        assert m.options["A"] == "goes"
        assert m.difficulty == 4


class TestMistakeQuery:
    """错题查询"""

    def test_get_mistake_by_id(self, db, seed_mistake):
        svc = MistakeService(db)
        m = svc.get_mistake_by_id(seed_mistake["mistake"].id, seed_mistake["user"].id)
        assert m is not None
        assert m.question == seed_mistake["mistake"].question

    def test_get_mistake_wrong_user(self, db, seed_mistake):
        """其他用户看不到"""
        svc = MistakeService(db)
        assert svc.get_mistake_by_id(seed_mistake["mistake"].id, 99999) is None

    def test_get_mistakes_by_user(self, db, seed_user):
        svc = MistakeService(db)
        svc.create_mistake(seed_user.id, "Q1", "A1")
        svc.create_mistake(seed_user.id, "Q2", "A2")
        mistakes = svc.get_mistakes_by_user(seed_user.id)
        assert mistakes["total"] >= 2
        assert len(mistakes["items"]) >= 2

    def test_get_mistakes_pagination(self, db, seed_user):
        svc = MistakeService(db)
        for i in range(5):
            svc.create_mistake(seed_user.id, f"Q{i}", f"A{i}")
        page1 = svc.get_mistakes_by_user(seed_user.id, page=1, page_size=2)
        page2 = svc.get_mistakes_by_user(seed_user.id, page=2, page_size=2)
        assert len(page1["items"]) == 2
        assert len(page2["items"]) == 2

    def test_search_mistakes(self, db, seed_user):
        svc = MistakeService(db)
        svc.create_mistake(seed_user.id, "The cat sat on the mat.", "sat")
        results = svc.search_mistakes(seed_user.id, "cat")
        assert len(results) >= 1


class TestMistakeUpdate:
    """错题更新"""

    def test_update_mistake(self, db, seed_mistake):
        svc = MistakeService(db)
        mid = seed_mistake["mistake"].id
        uid = seed_mistake["user"].id
        m = svc.update_mistake(mid, uid, question="Updated question")
        assert m.question == "Updated question"

    def test_update_mistake_not_found(self, db, seed_user):
        svc = MistakeService(db)
        with pytest.raises(ValueError, match="错题不存在"):
            svc.update_mistake(99999, seed_user.id, question="x")

    def test_update_mistake_tags(self, db, seed_mistake):
        svc = MistakeService(db)
        mid = seed_mistake["mistake"].id
        uid = seed_mistake["user"].id
        svc.update_mistake(mid, uid, tags=["新标签A", "新标签B"])
        tags = db.query(MistakeTag).filter(MistakeTag.mistake_id == mid).all()
        assert len(tags) == 2


class TestMistakeDelete:
    """错题逻辑删除"""

    def test_delete_mistake(self, db, seed_mistake):
        svc = MistakeService(db)
        mid = seed_mistake["mistake"].id
        uid = seed_mistake["user"].id
        result = svc.delete_mistake(mid, uid)
        assert result is True
        assert svc.get_mistake_by_id(mid, uid) is None
        stored = svc.get_mistake_by_id(mid, uid, include_deleted=True)
        assert stored is not None
        assert stored.is_deleted is True

    def test_delete_mistake_keeps_learning_history(self, db, seed_mistake):
        svc = MistakeService(db)
        mid = seed_mistake["mistake"].id
        uid = seed_mistake["user"].id

        session = PracticeSession(
            user_id=uid,
            total_count=1,
            correct_count=1,
            status="completed",
        )
        db.add(session)
        db.flush()

        record = LearningRecord(
            user_id=uid,
            mistake_id=mid,
            session_id=session.id,
            is_correct=True,
        )
        db.add(record)
        db.commit()

        svc.delete_mistake(mid, uid)

        assert db.query(LearningRecord).filter(LearningRecord.mistake_id == mid).count() == 1
        saved_session = db.query(PracticeSession).filter(PracticeSession.id == session.id).first()
        assert saved_session.total_count == 1
        assert saved_session.correct_count == 1

    def test_delete_mistake_not_found(self, db, seed_user):
        svc = MistakeService(db)
        with pytest.raises(ValueError, match="错题不存在"):
            svc.delete_mistake(99999, seed_user.id)


class TestMistakeArchive:
    """错题归档 / 取消归档"""

    def test_archive_and_unarchive(self, db, seed_mistake):
        svc = MistakeService(db)
        mid = seed_mistake["mistake"].id
        uid = seed_mistake["user"].id

        m = svc.archive_mistake(mid, uid)
        assert m.is_archived is True

        m = svc.unarchive_mistake(mid, uid)
        assert m.is_archived is False

    def test_archive_not_found(self, db, seed_user):
        svc = MistakeService(db)
        with pytest.raises(ValueError, match="错题不存在"):
            svc.archive_mistake(99999, seed_user.id)


class TestMistakeAddTags:
    """add_tags_to_mistake 标签关联"""

    def test_add_tags_creates_new_tag(self, db, seed_user):
        svc = MistakeService(db)
        m = svc.create_mistake(seed_user.id, "Q", "A")
        svc.add_tags_to_mistake(m.id, ["全新标签"], user_id=seed_user.id)
        tag = db.query(Tag).filter(Tag.name == "全新标签").first()
        assert tag is not None
        assert tag.user_id == seed_user.id

    def test_add_tags_reuses_existing(self, db, seed_user):
        svc = MistakeService(db)
        t = Tag(name="已有标签", type="custom", user_id=seed_user.id)
        db.add(t)
        db.flush()

        m = svc.create_mistake(seed_user.id, "Q", "A")
        svc.add_tags_to_mistake(m.id, ["已有标签"], user_id=seed_user.id)
        # 不应重复创建
        count = db.query(Tag).filter(Tag.name == "已有标签").count()
        assert count == 1


class TestMistakeExport:
    """错题导出"""

    def test_export_json(self, db, seed_mistake):
        svc = MistakeService(db)
        uid = seed_mistake["user"].id
        result = svc.export_mistakes(uid, format="json")
        assert isinstance(result, list)
        assert len(result) >= 1
        assert "question" in result[0]
        assert "tags" in result[0]


class TestMistakeImport:
    """错题导入"""

    def test_import_mistakes_partial_success_is_atomic_per_item(self, db, seed_user):
        svc = MistakeService(db)
        db.add_all([
            Tag(name="正常标签", type="custom", user_id=seed_user.id),
            Tag(name="触发失败", type="custom", user_id=seed_user.id),
        ])
        db.commit()
        original_add_tags = svc.add_tags_to_mistake

        def failing_add_tags(mistake_id, tags, user_id=None, auto_commit=True):
            if "触发失败" in tags:
                raise RuntimeError("标签写入失败")
            return original_add_tags(mistake_id, tags, user_id=user_id, auto_commit=auto_commit)

        items = [
            {
                "question": "Q1",
                "correct_answer": "A1",
                "tags": ["正常标签"],
            },
            {
                "question": "Q2",
                "correct_answer": "A2",
                "tags": ["触发失败"],
            },
        ]

        with patch.object(svc, "add_tags_to_mistake", side_effect=failing_add_tags):
            result = svc.import_mistakes(seed_user.id, items)

        assert result["success_count"] == 1
        assert result["error_count"] == 1
        assert db.query(Mistake).filter(
            Mistake.user_id == seed_user.id,
            Mistake.is_deleted == False
        ).count() == 1
        assert db.query(Mistake).filter(Mistake.question == "Q2").count() == 0


class TestMistakeDashboard:
    """Dashboard 统计"""

    def test_dashboard_statistics(self, db, seed_user):
        svc = MistakeService(db)
        svc.create_mistake(seed_user.id, "Q1", "A1")
        stats = svc.get_dashboard_statistics(seed_user.id)
        assert "total_mistakes" in stats
        assert "solved" in stats
        assert "pending" in stats
        assert "accuracy" in stats
        assert "tag_distribution" in stats
        assert stats["total_mistakes"] >= 1


class TestMistakeAnalysis:
    """数据分析统计"""

    def test_analysis_statistics(self, db, seed_mistake):
        svc = MistakeService(db)
        uid = seed_mistake["user"].id
        stats = svc.get_analysis_statistics(uid)
        assert "difficulty_distribution" in stats
        assert "type_distribution" in stats
        assert "weak_points" in stats
        assert "trend_data" in stats
        assert len(stats["trend_data"]) == 30  # 最近 30 天
