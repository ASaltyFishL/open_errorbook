"""ConfigService 单元测试"""

import pytest
from app.services.config_service import ConfigService
from app.database import SystemConfig, ApiConfig


class TestSystemConfig:
    """系统配置 CRUD"""

    def test_set_and_get_config(self, db):
        svc = ConfigService(db)
        svc.set_config("test.key", "test_value", "测试配置")
        assert svc.get_config("test.key") == "test_value"

    def test_get_config_not_found(self, db):
        svc = ConfigService(db)
        assert svc.get_config("nonexistent") is None

    def test_update_existing_config(self, db):
        svc = ConfigService(db)
        svc.set_config("k", "v1")
        svc.set_config("k", "v2")
        assert svc.get_config("k") == "v2"

    def test_get_all_configs(self, db):
        svc = ConfigService(db)
        svc.set_config("a", "1")
        svc.set_config("b", "2")
        configs = svc.get_all_configs()
        assert configs["a"] == "1"
        assert configs["b"] == "2"

    def test_delete_config(self, db):
        svc = ConfigService(db)
        svc.set_config("del_me", "value")
        assert svc.delete_config("del_me") is True
        assert svc.get_config("del_me") is None

    def test_delete_nonexistent_config(self, db):
        svc = ConfigService(db)
        assert svc.delete_config("ghost") is False


class TestRecommendationWeights:
    """推荐算法权重（用户级）"""

    def test_default_weights(self, db):
        svc = ConfigService(db)
        weights = svc.get_recommendation_weights()
        assert "knowledge_frequency" in weights
        assert abs(sum(weights.values()) - 1.0) < 0.01  # 权重和约为 1

    def test_default_weights_with_user(self, db, seed_user):
        """未配置时返回默认值"""
        svc = ConfigService(db)
        weights = svc.get_recommendation_weights(user_id=seed_user.id)
        assert weights["knowledge_frequency"] == 0.25

    def test_set_and_get_weights(self, db, seed_user):
        svc = ConfigService(db)
        new_weights = {
            "knowledge_frequency": 0.3,
            "error_severity": 0.3,
            "review_interval": 0.2,
            "question_repetition": 0.1,
            "mastery_level": 0.1,
        }
        result = svc.set_recommendation_weights(new_weights, user_id=seed_user.id)
        assert result["knowledge_frequency"] == 0.3

        # 重新读取确认持久化
        weights2 = svc.get_recommendation_weights(user_id=seed_user.id)
        assert weights2["knowledge_frequency"] == 0.3

    def test_different_users_isolated(self, db, seed_user):
        """不同用户权重互不影响"""
        from app.database import User
        user2 = User(username="user2", email="u2@t.com", password_hash="x", nickname="u2")
        db.add(user2)
        db.flush()

        svc = ConfigService(db)
        svc.set_recommendation_weights({"knowledge_frequency": 0.5}, user_id=seed_user.id)
        svc.set_recommendation_weights({"knowledge_frequency": 0.8}, user_id=user2.id)

        assert svc.get_recommendation_weights(seed_user.id)["knowledge_frequency"] == 0.5
        assert svc.get_recommendation_weights(user2.id)["knowledge_frequency"] == 0.8


class TestSystemInfo:
    """系统信息"""

    def test_get_system_info(self, db):
        svc = ConfigService(db)
        info = svc.get_system_info()
        assert info["version"] == "1.0.0"
        assert info["status"] == "running"


class TestProviderFields:
    """服务商字段定义"""

    def test_provider_fields(self, db):
        svc = ConfigService(db)
        fields = svc.get_provider_fields()
        assert "baidu" in fields
        assert "doubao" in fields
        assert "aliyun_oss" in fields
        for provider, info in fields.items():
            assert "provider_type" in info
            assert "fields" in info


class TestUserApiConfig:
    """用户 API 配置管理"""

    def test_create_api_config(self, db, seed_user):
        svc = ConfigService(db)
        result = svc.create_api_config(seed_user.id, {
            "config_name": "我的百度OCR",
            "provider": "baidu",
            "config_data": {"api_key": "ak123456789", "secret_key": "sk123456789"},
        })
        assert result["id"] is not None
        assert result["provider"] == "baidu"
        assert result["is_active"] is True  # 第一个自动激活

    def test_create_second_config_inactive(self, db, seed_user):
        """同一提供商第二个配置默认不激活"""
        svc = ConfigService(db)
        svc.create_api_config(seed_user.id, {
            "config_name": "百度1",
            "provider": "baidu",
            "config_data": {"api_key": "ak111111111", "secret_key": "sk111111111"},
        })
        c2 = svc.create_api_config(seed_user.id, {
            "config_name": "百度2",
            "provider": "baidu",
            "config_data": {"api_key": "ak222222222", "secret_key": "sk222222222"},
        })
        assert c2["is_active"] is False

    def test_create_config_missing_required(self, db, seed_user):
        svc = ConfigService(db)
        with pytest.raises(ValueError):
            svc.create_api_config(seed_user.id, {
                "config_name": "百度",
                "provider": "baidu",
                "config_data": {"api_key": "", "secret_key": ""},
            })

    def test_create_config_invalid_provider(self, db, seed_user):
        svc = ConfigService(db)
        with pytest.raises(ValueError, match="不支持的服务提供商"):
            svc.create_api_config(seed_user.id, {
                "config_name": "x",
                "provider": "unknown_provider",
                "config_data": {},
            })

    def test_get_user_api_configs(self, db, seed_user):
        svc = ConfigService(db)
        svc.create_api_config(seed_user.id, {
            "config_name": "豆包AI",
            "provider": "doubao",
            "config_data": {"api_key": "dk123456789"},
        })
        configs = svc.get_user_api_configs(seed_user.id)
        assert len(configs) >= 1

    def test_update_api_config(self, db, seed_user):
        svc = ConfigService(db)
        created = svc.create_api_config(seed_user.id, {
            "config_name": "初始名",
            "provider": "doubao",
            "config_data": {"api_key": "dk123456789"},
        })
        updated = svc.update_api_config(seed_user.id, created["id"], {
            "config_name": "新名字",
        })
        assert updated["config_name"] == "新名字"

    def test_delete_api_config(self, db, seed_user):
        svc = ConfigService(db)
        created = svc.create_api_config(seed_user.id, {
            "config_name": "待删除",
            "provider": "doubao",
            "config_data": {"api_key": "dk123456789"},
        })
        result = svc.delete_api_config(seed_user.id, created["id"])
        assert result is True

    def test_activate_api_config(self, db, seed_user):
        svc = ConfigService(db)
        c1 = svc.create_api_config(seed_user.id, {
            "config_name": "百度1",
            "provider": "baidu",
            "config_data": {"api_key": "ak111111111", "secret_key": "sk111111111"},
        })
        c2 = svc.create_api_config(seed_user.id, {
            "config_name": "百度2",
            "provider": "baidu",
            "config_data": {"api_key": "ak222222222", "secret_key": "sk222222222"},
        })
        # 激活第二个
        result = svc.activate_api_config(seed_user.id, c2["id"])
        assert result["is_active"] is True
        # 第一个应被取消激活
        c1_refreshed = db.query(ApiConfig).get(c1["id"])
        assert c1_refreshed.is_active is False

    def test_deactivate_api_config(self, db, seed_user):
        svc = ConfigService(db)
        created = svc.create_api_config(seed_user.id, {
            "config_name": "百度",
            "provider": "baidu",
            "config_data": {"api_key": "ak111111111", "secret_key": "sk111111111"},
        })
        result = svc.deactivate_api_config(seed_user.id, created["id"])
        assert result["is_active"] is False


class TestBuildUserSettings:
    """build_user_settings 覆盖 .env 配置"""

    def test_no_active_configs_returns_base(self, db, seed_user):
        from app.config.settings import AppSettings
        svc = ConfigService(db)
        base = AppSettings.from_env()
        result = svc.build_user_settings(seed_user.id, base)
        # 没有激活配置，直接返回 base
        assert result is base

    def test_overrides_baidu_keys(self, db, seed_user):
        from app.config.settings import AppSettings
        svc = ConfigService(db)
        svc.create_api_config(seed_user.id, {
            "config_name": "百度覆盖",
            "provider": "baidu",
            "config_data": {"api_key": "OVERRIDDEN_AK", "secret_key": "OVERRIDDEN_SK"},
        })
        base = AppSettings.from_env()
        result = svc.build_user_settings(seed_user.id, base)
        assert result.baidu_api_key == "OVERRIDDEN_AK"
        assert result.baidu_secret_key == "OVERRIDDEN_SK"
        # 其他字段不变
        assert result.db_host == base.db_host
