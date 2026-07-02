"""LearningService 单元测试"""

import pytest
from datetime import datetime, timedelta
from app.services.learning_service import LearningService
from app.database import LearningProgress, LearningRecord, Tag, MistakeTag


class TestLearningProgress:
    """学习进度更新"""

    def test_create_progress_on_first_attempt(self, db, seed_mistake):
        svc = LearningService(db)
        uid = seed_mistake["user"].id
        tag_id = seed_mistake["tag"].id
        progress = svc.update_learning_progress(uid, tag_id, is_correct=True)
        assert progress.review_count == 1
        assert progress.correct_count == 1
        assert progress.mastery_score > 0

    def test_progress_increases_on_correct(self, db, seed_mistake):
        svc = LearningService(db)
        uid = seed_mistake["user"].id
        tag_id = seed_mistake["tag"].id
        p1 = svc.update_learning_progress(uid, tag_id, is_correct=True)
        score1 = p1.mastery_score
        p2 = svc.update_learning_progress(uid, tag_id, is_correct=True)
        assert p2.mastery_score > score1
        assert p2.review_count == 2

    def test_progress_decreases_on_wrong(self, db, seed_mistake):
        svc = LearningService(db)
        uid = seed_mistake["user"].id
        tag_id = seed_mistake["tag"].id
        svc.update_learning_progress(uid, tag_id, is_correct=True)
        svc.update_learning_progress(uid, tag_id, is_correct=True)
        p = svc.update_learning_progress(uid, tag_id, is_correct=False)
        # 应该低于连续答对两次的分数
        assert p.mastery_score < 0.3

    def test_mastery_level_transition(self, db, seed_mistake):
        """掌握等级随分数变化"""
        svc = LearningService(db)
        uid = seed_mistake["user"].id
        tag_id = seed_mistake["tag"].id
        # 多次答对让分数升高
        for _ in range(10):
            p = svc.update_learning_progress(uid, tag_id, is_correct=True, time_spent=10)
        assert p.mastery_level == "掌握"

    def test_fast_answer_bonus(self, db, seed_mistake):
        """快速答题额外加分"""
        svc = LearningService(db)
        uid = seed_mistake["user"].id
        tag_id = seed_mistake["tag"].id
        p_fast = svc.update_learning_progress(uid, tag_id, is_correct=True, time_spent=10)
        # 分数应高于 0.1（基础分 0.1 + 快速加分 0.05）
        assert p_fast.mastery_score >= 0.15

    def test_score_clamped_to_zero(self, db, seed_mistake):
        """分数不会低于 0"""
        svc = LearningService(db)
        uid = seed_mistake["user"].id
        tag_id = seed_mistake["tag"].id
        for _ in range(5):
            p = svc.update_learning_progress(uid, tag_id, is_correct=False)
        assert p.mastery_score >= 0.0


class TestRecordLearningActivity:
    """记录学习活动"""

    def test_record_activity(self, db, seed_mistake):
        svc = LearningService(db)
        uid = seed_mistake["user"].id
        mid = seed_mistake["mistake"].id
        record = svc.record_learning_activity(uid, mid, is_correct=True, time_spent=20)
        assert record.id is not None
        assert record.is_correct is True

    def test_record_updates_tag_progress(self, db, seed_mistake):
        """记录学习活动后自动更新关联标签的学习进度"""
        svc = LearningService(db)
        uid = seed_mistake["user"].id
        mid = seed_mistake["mistake"].id
        svc.record_learning_activity(uid, mid, is_correct=True)

        tag_id = seed_mistake["tag"].id
        progress = db.query(LearningProgress).filter(
            LearningProgress.user_id == uid,
            LearningProgress.tag_id == tag_id,
        ).first()
        assert progress is not None
        assert progress.review_count >= 1


class TestLearningQuery:
    """学习记录 / 进度查询"""

    def test_get_learning_progress(self, db, seed_mistake):
        svc = LearningService(db)
        uid = seed_mistake["user"].id
        svc.update_learning_progress(uid, seed_mistake["tag"].id, True)
        result = svc.get_learning_progress(uid)
        assert isinstance(result, list)
        assert len(result) >= 1

    def test_get_learning_records(self, db, seed_mistake):
        svc = LearningService(db)
        uid = seed_mistake["user"].id
        mid = seed_mistake["mistake"].id
        svc.record_learning_activity(uid, mid, is_correct=False)
        records = svc.get_learning_records(uid)
        assert len(records) >= 1

    def test_get_learning_records_pagination(self, db, seed_mistake):
        svc = LearningService(db)
        uid = seed_mistake["user"].id
        mid = seed_mistake["mistake"].id
        for _ in range(5):
            svc.record_learning_activity(uid, mid, is_correct=True)
        page = svc.get_learning_records(uid, page=1, page_size=2)
        assert len(page) == 2


class TestLearningStatistics:
    """学习统计"""

    def test_statistics_basic(self, db, seed_mistake):
        svc = LearningService(db)
        uid = seed_mistake["user"].id
        mid = seed_mistake["mistake"].id
        svc.record_learning_activity(uid, mid, is_correct=True)
        svc.record_learning_activity(uid, mid, is_correct=False)

        stats = svc.get_learning_statistics(uid, days=7)
        assert stats["total_attempts"] == 2
        assert stats["correct_attempts"] == 1
        assert 0 < stats["accuracy"] < 1
        assert "mastery_distribution" in stats
        assert "daily_data" in stats


class TestReviewSchedule:
    """复习计划"""

    def test_never_reviewed_items_included(self, db, seed_mistake):
        """从未复习过的知识点应出现在计划中"""
        svc = LearningService(db)
        uid = seed_mistake["user"].id
        tag_id = seed_mistake["tag"].id

        # 手动创建 progress，不设 last_reviewed_at
        progress = LearningProgress(
            user_id=uid,
            tag_id=tag_id,
            mastery_level="陌生",
            mastery_score=0.0,
            review_count=0,
        )
        db.add(progress)
        db.flush()

        schedule = svc.get_review_schedule(uid)
        tag_ids_in_schedule = [s["tag_id"] for s in schedule]
        assert tag_id in tag_ids_in_schedule
        # 未复习的应 priority=0
        for item in schedule:
            if item["tag_id"] == tag_id:
                assert item["priority"] == 0

    def test_reviewed_items_scheduled(self, db, seed_mistake):
        svc = LearningService(db)
        uid = seed_mistake["user"].id
        tag_id = seed_mistake["tag"].id
        svc.update_learning_progress(uid, tag_id, is_correct=False)
        schedule = svc.get_review_schedule(uid, days_ahead=30)
        # 陌生级别 → 1 天后复习，肯定在 30 天范围内
        assert len(schedule) >= 1


class TestRecentActivities:
    """最近学习活动"""

    def test_recent_activities(self, db, seed_mistake):
        svc = LearningService(db)
        uid = seed_mistake["user"].id
        mid = seed_mistake["mistake"].id
        svc.record_learning_activity(uid, mid, is_correct=True)
        activities = svc.get_recent_activities(uid, limit=5)
        assert isinstance(activities, list)
        assert len(activities) >= 1
