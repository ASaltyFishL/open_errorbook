import unittest
from unittest.mock import MagicMock, patch
from sqlalchemy.orm import Session

from app.services.auth_service import AuthService
from app.services.mistake_service import MistakeService
from app.services.tag_service import TagService
from app.services.learning_service import LearningService
from app.services.recommendation_service import RecommendationService
from app.services.config_service import ConfigService
from app.database import User, Mistake, Tag, LearningProgress

class TestCoreServices(unittest.TestCase):
    
    def setUp(self):
        # 创建模拟数据库会话
        self.mock_db = MagicMock(spec=Session)
    
    def test_auth_service_register_user(self):
        """测试用户注册功能"""
        # 模拟数据库查询结果
        self.mock_db.query.return_value.filter.return_value.first.return_value = None
        
        auth_service = AuthService(self.mock_db)
        
        # 测试注册新用户
        user = auth_service.register_user(
            username="testuser",
            email="test@example.com",
            password="password123",
            nickname="Test User",
            grade="高一"
        )
        
        # 验证结果
        self.assertEqual(user.username, "testuser")
        self.assertEqual(user.email, "test@example.com")
        self.assertEqual(user.nickname, "Test User")
        self.assertEqual(user.grade, "高一")
        self.mock_db.add.assert_called_once()
        self.mock_db.commit.assert_called_once()
    
    def test_mistake_service_create_mistake(self):
        """测试创建错题功能"""
        mistake_service = MistakeService(self.mock_db)
        
        # 测试创建错题
        mistake = mistake_service.create_mistake(
            user_id=1,
            question="What's the capital of France?",
            correct_answer="Paris",
            analysis="France is a country in Europe.",
            category="英语",
            difficulty=2,
            tags=["geography", "capital"]
        )
        
        # 验证结果
        self.assertEqual(mistake.question, "What's the capital of France?")
        self.assertEqual(mistake.correct_answer, "Paris")
        self.assertEqual(mistake.difficulty, 2)
        self.mock_db.add.assert_called()
    
    def test_tag_service_create_tag(self):
        """测试创建标签功能"""
        # 模拟数据库查询结果
        self.mock_db.query.return_value.filter.return_value.first.return_value = None
        
        tag_service = TagService(self.mock_db)
        
        # 测试创建标签
        tag = tag_service.create_tag("geography", "knowledge_point")
        
        # 验证结果
        self.assertEqual(tag.name, "geography")
        self.assertEqual(tag.type, "knowledge_point")
        self.mock_db.add.assert_called_once()
        self.mock_db.commit.assert_called_once()
    
    def test_learning_service_update_progress(self):
        """测试更新学习进度功能"""
        # 模拟数据库查询结果
        self.mock_db.query.return_value.filter.return_value.first.return_value = None
        
        learning_service = LearningService(self.mock_db)
        
        # 测试更新学习进度
        progress = learning_service.update_learning_progress(
            user_id=1,
            tag_id=1,
            is_correct=True,
            time_spent=20
        )
        
        # 验证结果
        self.assertEqual(progress.user_id, 1)
        self.assertEqual(progress.tag_id, 1)
        self.assertEqual(progress.mastery_level, "陌生")
        self.mock_db.add.assert_called_once()
        self.mock_db.commit.assert_called_once()
    
    def test_recommendation_service_calculate_score(self):
        """测试推荐算法分数计算"""
        # 模拟错题对象
        mock_mistake = MagicMock(spec=Mistake)
        mock_mistake.id = 1
        mock_mistake.difficulty = 3
        mock_mistake.is_archived = False
        mock_mistake.created_at = None
        
        # 使用预加载数据避免复杂的 DB mock
        preloaded = {
            "mistake_tag_map": {1: [10]},
            "tag_mistake_counts": {10: 5},
            "last_review_map": {},
            "learning_progress_map": {},
            "type_count_map": {"choice": 3},
            "mastery_map": {},
        }
        
        recommendation_service = RecommendationService(self.mock_db)
        
        # 测试计算推荐分数
        weights = {
            "knowledge_frequency": 0.25,
            "error_severity": 0.2,
            "review_interval": 0.25,
            "question_repetition": 0.15,
            "mastery_level": 0.15
        }
        
        score = recommendation_service.calculate_mistake_score(
            mock_mistake,
            user_id=1,
            weights=weights,
            preloaded=preloaded
        )
        
        # 验证结果
        self.assertGreater(score, 0)
    
    def test_config_service_get_recommendation_weights(self):
        """测试获取推荐权重功能"""
        # 模拟数据库查询结果
        self.mock_db.query.return_value.filter.return_value.first.return_value = None
        
        config_service = ConfigService(self.mock_db)
        
        # 测试获取推荐权重
        weights = config_service.get_recommendation_weights()
        
        # 验证结果
        self.assertIn("knowledge_frequency", weights)
        self.assertIn("error_severity", weights)
        self.assertIn("review_interval", weights)
        self.assertIn("question_repetition", weights)
        self.assertIn("mastery_level", weights)

if __name__ == '__main__':
    unittest.main()
