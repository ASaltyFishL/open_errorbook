"""RecommendationService 单元测试"""

import pytest
from app.services.recommendation_service import RecommendationService
from app.services.mistake_service import MistakeService
from app.services.learning_service import LearningService
from app.database import Mistake, Tag, MistakeTag, LearningProgress


def _create_sample_mistakes(db, user_id, count=5):
    """辅助：批量创建测试错题并关联标签"""
    tag = Tag(name="测试推荐标签", type="knowledge_point", user_id=None)
    question_choice_tag = Tag(name="choice", type="question_type", user_id=None)
    question_fill_blank_tag = Tag(name="fill_blank", type="question_type", user_id=None)
    db.add_all([tag, question_choice_tag, question_fill_blank_tag])
    db.flush()

    mistakes = []
    for i in range(count):
        question_type_tag = question_choice_tag if i % 2 == 0 else question_fill_blank_tag
        m = Mistake(
            user_id=user_id,
            question=f"推荐测试题 {i}",
            correct_answer=f"Answer {i}",
            difficulty=i % 5 + 1,
            source="manual",
        )
        db.add(m)
        db.flush()
        db.add(MistakeTag(mistake_id=m.id, tag_id=tag.id))
        db.add(MistakeTag(mistake_id=m.id, tag_id=question_type_tag.id))
        mistakes.append(m)

    db.flush()
    return mistakes, tag


class TestPreloadScoringData:
    """_preload_scoring_data 批量预加载"""

    def test_returns_all_keys(self, db, seed_user):
        mistakes, tag = _create_sample_mistakes(db, seed_user.id, count=3)
        svc = RecommendationService(db)
        data = svc._preload_scoring_data(seed_user.id, [m.id for m in mistakes])
        assert "mistake_tag_map" in data
        assert "tag_mistake_counts" in data
        assert "last_review_map" in data
        assert "question_type_tag_map" in data
        assert "type_count_map" in data
        assert "mastery_map" in data

    def test_tag_map_populated(self, db, seed_user):
        mistakes, tag = _create_sample_mistakes(db, seed_user.id, count=2)
        svc = RecommendationService(db)
        data = svc._preload_scoring_data(seed_user.id, [m.id for m in mistakes])
        for m in mistakes:
            assert m.id in data["mistake_tag_map"]
            assert tag.id in data["mistake_tag_map"][m.id]


class TestCalculateMistakeScore:
    """错题推荐评分"""

    def test_score_positive(self, db, seed_user):
        mistakes, tag = _create_sample_mistakes(db, seed_user.id, count=1)
        svc = RecommendationService(db)
        weights = {
            "knowledge_frequency": 0.25,
            "error_severity": 0.2,
            "review_interval": 0.25,
            "question_repetition": 0.15,
            "mastery_level": 0.15,
        }
        score = svc.calculate_mistake_score(mistakes[0], seed_user.id, weights)
        assert score > 0

    def test_higher_difficulty_higher_severity(self, db, seed_user):
        """难度越高，错因严重度分数越高"""
        svc = RecommendationService(db)
        weights = {
            "knowledge_frequency": 0,
            "error_severity": 1.0,
            "review_interval": 0,
            "question_repetition": 0,
            "mastery_level": 0,
        }
        m_easy = Mistake(user_id=seed_user.id, question="E", correct_answer="A", difficulty=1)
        m_hard = Mistake(user_id=seed_user.id, question="H", correct_answer="A", difficulty=5)
        db.add_all([m_easy, m_hard])
        db.flush()

        s_easy = svc.calculate_mistake_score(m_easy, seed_user.id, weights)
        s_hard = svc.calculate_mistake_score(m_hard, seed_user.id, weights)
        assert s_hard > s_easy


class TestGetRecommendedMistakes:
    """推荐列表"""

    def test_empty_when_no_mistakes(self, db, seed_user):
        svc = RecommendationService(db)
        result = svc.get_recommended_mistakes(seed_user.id)
        assert result == []

    def test_returns_sorted_list(self, db, seed_user):
        _create_sample_mistakes(db, seed_user.id, count=5)
        svc = RecommendationService(db)
        result = svc.get_recommended_mistakes(seed_user.id, limit=3)
        assert len(result) == 3
        # 分数从高到低
        scores = [r["score"] for r in result]
        assert scores == sorted(scores, reverse=True)

    def test_limit_10_with_15_mistakes(self, db, seed_user):
        """创建15道题，请求10道，确认返回10道"""
        _create_sample_mistakes(db, seed_user.id, count=15)
        svc = RecommendationService(db)
        result = svc.get_recommended_mistakes(seed_user.id, limit=10)
        assert len(result) == 10

    def test_limit_larger_than_available(self, db, seed_user):
        """创建3道题，请求10道，返回全部3道"""
        _create_sample_mistakes(db, seed_user.id, count=3)
        svc = RecommendationService(db)
        result = svc.get_recommended_mistakes(seed_user.id, limit=10)
        assert len(result) == 3

    def test_null_difficulty_not_excluded_by_range(self, db, seed_user):
        """difficulty为NULL的题目不应被难度范围过滤排除"""
        m = Mistake(
            user_id=seed_user.id,
            question="NULL difficulty question",
            correct_answer="A",
            difficulty=None,
        )
        db.add(m)
        db.flush()
        svc = RecommendationService(db)
        result = svc.get_recommended_mistakes(
            seed_user.id, limit=10, min_difficulty=1, max_difficulty=5
        )
        assert len(result) == 1
        assert result[0]["question"] == "NULL difficulty question"

    def test_result_has_required_fields(self, db, seed_user):
        _create_sample_mistakes(db, seed_user.id, count=2)
        svc = RecommendationService(db)
        result = svc.get_recommended_mistakes(seed_user.id, limit=1)
        item = result[0]
        for key in ("id", "question", "correct_answer", "difficulty", "score", "tags"):
            assert key in item


class TestGetByQuestionType:
    """按题型推荐"""

    def test_filter_by_type(self, db, seed_user):
        _create_sample_mistakes(db, seed_user.id, count=6)
        svc = RecommendationService(db)
        result = svc.get_recommended_mistakes_by_question_type(
            seed_user.id, "choice", limit=10
        )
        for item in result:
            assert "choice" in item["tags"]


class TestDailyAndWeakness:
    """每日推荐 / 薄弱推荐"""

    def test_daily_recommendation(self, db, seed_user):
        _create_sample_mistakes(db, seed_user.id, count=3)
        svc = RecommendationService(db)
        result = svc.get_daily_recommendation(seed_user.id, limit=2)
        assert len(result) <= 2

    def test_weakness_recommendation(self, db, seed_user):
        _create_sample_mistakes(db, seed_user.id, count=3)
        svc = RecommendationService(db)
        result = svc.get_weakness_recommendation(seed_user.id, limit=2)
        assert isinstance(result, list)
