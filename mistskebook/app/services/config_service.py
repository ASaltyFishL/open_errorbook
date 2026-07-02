from dataclasses import replace
from typing import Dict, Any, Optional, List
from sqlalchemy.orm import Session

from app.database import SystemConfig, ApiConfig, UserRecommendationWeight

class ConfigService:
    def __init__(self, db: Session):
        self.db = db
    
    def get_config(self, key: str) -> Optional[str]:
        """获取配置值"""
        config = self.db.query(SystemConfig).filter(
            SystemConfig.config_key == key
        ).first()
        return config.config_value if config else None
    
    def get_all_configs(self) -> Dict[str, str]:
        """获取所有配置"""
        configs = self.db.query(SystemConfig).all()
        return {config.config_key: config.config_value for config in configs}
    
    def set_config(self, key: str, value: str, description: str = None) -> SystemConfig:
        """设置配置值"""
        # 查找现有配置
        config = self.db.query(SystemConfig).filter(
            SystemConfig.config_key == key
        ).first()
        
        if config:
            # 更新现有配置
            config.config_value = value
            if description:
                config.description = description
        else:
            # 创建新配置
            config = SystemConfig(
                config_key=key,
                config_value=value,
                description=description
            )
            self.db.add(config)
        
        try:
            self.db.commit()
            self.db.refresh(config)
        except Exception:
            self.db.rollback()
            raise
        return config
    
    def delete_config(self, key: str) -> bool:
        """删除配置"""
        config = self.db.query(SystemConfig).filter(
            SystemConfig.config_key == key
        ).first()
        
        if not config:
            return False
        
        self.db.delete(config)
        try:
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        return True
    
    # =====================================================
    # 默认推荐权重常量
    # =====================================================
    DEFAULT_WEIGHTS = {
        "knowledge_frequency": 0.25,
        "error_severity": 0.2,
        "review_interval": 0.25,
        "question_repetition": 0.15,
        "mastery_level": 0.15,
    }

    def get_recommendation_weights(self, user_id: int = None) -> Dict[str, float]:
        """获取推荐算法权重（用户级优先，无记录则返回默认值）"""
        if user_id:
            record = self.db.query(UserRecommendationWeight).filter(
                UserRecommendationWeight.user_id == user_id
            ).first()
            if record and record.weights:
                # 合并：确保新增的默认 key 也存在
                merged = {**self.DEFAULT_WEIGHTS, **record.weights}
                return merged
        return dict(self.DEFAULT_WEIGHTS)
    
    def set_recommendation_weights(self, weights: Dict[str, float], user_id: int = None) -> Dict[str, float]:
        """设置推荐算法权重（用户级持久化）"""
        if not user_id:
            raise ValueError("必须指定用户 ID")

        record = self.db.query(UserRecommendationWeight).filter(
            UserRecommendationWeight.user_id == user_id
        ).first()

        # 只保留合法 key
        valid_keys = set(self.DEFAULT_WEIGHTS.keys())
        cleaned = {k: float(v) for k, v in weights.items() if k in valid_keys}

        if record:
            record.weights = {**record.weights, **cleaned}
        else:
            record = UserRecommendationWeight(user_id=user_id, weights={**self.DEFAULT_WEIGHTS, **cleaned})
            self.db.add(record)

        try:
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        return self.get_recommendation_weights(user_id)
    
    def get_system_info(self) -> Dict[str, Any]:
        """获取系统信息"""
        # 基础信息
        info = {
            "version": "1.0.0",
            "status": "running"
        }
        
        # 配置信息
        configs = self.get_all_configs()
        info["configs"] = configs
        
        return info
    
    def get_api_configs(self) -> Dict[str, Any]:
        """获取API配置信息（旧版兼容，返回系统级配置）"""
        return {
            "ocr_provider": self.get_config("api.ocr.provider") or "baidu",
            "ocr_baidu_enabled": self.get_config("api.ocr.baidu.enabled") or "true",
            "ocr_aliyun_enabled": self.get_config("api.ocr.aliyun.enabled") or "false",
            "ai_provider": self.get_config("api.ai.provider") or "doubao",
            "ai_doubao_enabled": self.get_config("api.ai.doubao.enabled") or "true",
            "feature_ocr_enabled": self.get_config("feature.ocr.enabled") or "true",
            "feature_ai_optimization_enabled": self.get_config("feature.ai.optimization.enabled") or "true",
            "feature_recommendation_enabled": self.get_config("feature.recommendation.enabled") or "true",
        }
    
    # =====================================================
    # 用户 API 配置管理（基于 api_configs 表）
    # =====================================================
    
    # 各提供商需要的密钥字段定义
    PROVIDER_FIELDS = {
        "baidu": {
            "provider_type": "ocr",
            "label": "百度 OCR",
            "fields": [
                {"key": "api_key", "label": "API Key", "required": True, "placeholder": "请输入百度 API Key"},
                {"key": "secret_key", "label": "Secret Key", "required": True, "placeholder": "请输入百度 Secret Key"},
            ]
        },
        "aliyun": {
            "provider_type": "ocr",
            "label": "阿里云 OCR",
            "fields": [
                {"key": "access_key_id", "label": "Access Key ID", "required": True, "placeholder": "请输入阿里云 Access Key ID"},
                {"key": "access_key_secret", "label": "Access Key Secret", "required": True, "placeholder": "请输入阿里云 Access Key Secret"},
            ]
        },
        "paddle": {
            "provider_type": "ocr",
            "label": "PaddleOCR (AI Studio)",
            "fields": [
                {"key": "access_token", "label": "Access Token", "required": True, "placeholder": "在 aistudio.baidu.com/usercenter/token 获取"},
                {"key": "ocr_url", "label": "API 地址", "required": False, "placeholder": "留空使用默认地址", "default": ""},
            ]
        },
        "doubao": {
            "provider_type": "ai",
            "label": "豆包 AI",
            "fields": [
                {"key": "api_key", "label": "API Key", "required": True, "placeholder": "请输入豆包 API Key"},
                {"key": "model", "label": "模型名称", "required": False, "placeholder": "默认：doubao-seed-1-6-lite-251015", "default": "doubao-seed-1-6-lite-251015"},
            ]
        },
        "aliyun_oss": {
            "provider_type": "oss",
            "label": "阿里云 OSS",
            "fields": [
                {"key": "access_key_id", "label": "Access Key ID", "required": True, "placeholder": "请输入阿里云 Access Key ID"},
                {"key": "access_key_secret", "label": "Access Key Secret", "required": True, "placeholder": "请输入阿里云 Access Key Secret"},
                {"key": "oss_endpoint", "label": "OSS Endpoint", "required": True, "placeholder": "如 oss-cn-shenzhen.aliyuncs.com"},
                {"key": "bucket_name", "label": "Bucket 名称", "required": True, "placeholder": "请输入 OSS Bucket 名称"},
            ]
        }
    }
    
    def get_provider_fields(self) -> Dict[str, Any]:
        """获取所有提供商的字段定义（给前端渲染表单用）"""
        return self.PROVIDER_FIELDS
    
    def get_user_api_configs(self, user_id: int) -> List[Dict[str, Any]]:
        """获取用户所有 API 配置列表"""
        configs = self.db.query(ApiConfig).filter(
            ApiConfig.user_id == user_id
        ).order_by(ApiConfig.provider_type, ApiConfig.is_active.desc(), ApiConfig.created_at.desc()).all()
        
        result = []
        for config in configs:
            result.append(self._serialize_api_config(config))
        return result
    
    def get_user_active_config(self, user_id: int, provider_type: str) -> Optional[Dict[str, Any]]:
        """获取用户某类型的激活配置"""
        config = self.db.query(ApiConfig).filter(
            ApiConfig.user_id == user_id,
            ApiConfig.provider_type == provider_type,
            ApiConfig.is_active == True
        ).first()
        
        if config:
            return self._serialize_api_config(config, mask=False)
        return None

    def build_user_settings(self, user_id: int, base_settings):
        """
        用数据库中用户的所有激活 API 配置覆盖 base_settings。
        不同 provider 可以同时激活（如阿里云OCR + PaddleOCR + 豆包AI），互不干扰。
        返回一份新的 AppSettings，原实例不被修改。
        """
        active_configs = self.db.query(ApiConfig).filter(
            ApiConfig.user_id == user_id,
            ApiConfig.is_active == True
        ).all()

        if not active_configs:
            return base_settings

        overrides = {}

        for cfg in active_configs:
            data = cfg.config_data or {}
            provider = cfg.provider

            if provider == "baidu":
                if data.get("api_key"):
                    overrides["baidu_api_key"] = data["api_key"]
                if data.get("secret_key"):
                    overrides["baidu_secret_key"] = data["secret_key"]
            elif provider == "aliyun":
                if data.get("access_key_id"):
                    overrides["aliyun_access_key_id"] = data["access_key_id"]
                if data.get("access_key_secret"):
                    overrides["aliyun_access_key_secret"] = data["access_key_secret"]
            elif provider == "paddle":
                if data.get("access_token"):
                    overrides["aistudio_access_token"] = data["access_token"]
                if data.get("ocr_url"):
                    overrides["aistudio_ocr_url"] = data["ocr_url"]
            elif provider == "doubao":
                if data.get("api_key"):
                    overrides["doubao_api_key"] = data["api_key"]
                if data.get("model"):
                    overrides["doubao_model"] = data["model"]
            elif provider == "aliyun_oss":
                if data.get("access_key_id"):
                    overrides["oss_access_key_id"] = data["access_key_id"]
                if data.get("access_key_secret"):
                    overrides["oss_access_key_secret"] = data["access_key_secret"]
                if data.get("oss_endpoint"):
                    overrides["oss_endpoint"] = data["oss_endpoint"]
                if data.get("bucket_name"):
                    overrides["oss_bucket_name"] = data["bucket_name"]

        if not overrides:
            return base_settings

        return replace(base_settings, **overrides)
    
    def create_api_config(self, user_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
        """创建 API 配置"""
        config_name = data.get("config_name", "").strip()
        provider = data.get("provider", "").strip()
        config_data = data.get("config_data", {})
        
        if not config_name:
            raise ValueError("配置名称不能为空")
        if provider not in self.PROVIDER_FIELDS:
            raise ValueError(f"不支持的服务提供商: {provider}")
        
        provider_info = self.PROVIDER_FIELDS[provider]
        provider_type = provider_info["provider_type"]
        
        # 验证必填字段
        for field in provider_info["fields"]:
            if field["required"] and not config_data.get(field["key"], "").strip():
                raise ValueError(f"{field['label']} 不能为空")
        
        # 填充默认值
        for field in provider_info["fields"]:
            if "default" in field and not config_data.get(field["key"], "").strip():
                config_data[field["key"]] = field["default"]
        
        # 检查同一提供商是否有其他激活配置
        existing_active = self.db.query(ApiConfig).filter(
            ApiConfig.user_id == user_id,
            ApiConfig.provider == provider,
            ApiConfig.is_active == True
        ).count()
        
        # 如果同一提供商没有激活配置，新建的自动激活
        is_active = existing_active == 0
        
        config = ApiConfig(
            user_id=user_id,
            config_name=config_name,
            provider_type=provider_type,
            provider=provider,
            config_data=config_data,
            is_active=is_active
        )
        self.db.add(config)
        self.db.commit()
        self.db.refresh(config)
        
        return self._serialize_api_config(config)
    
    def update_api_config(self, user_id: int, config_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
        """更新 API 配置"""
        config = self.db.query(ApiConfig).filter(
            ApiConfig.id == config_id,
            ApiConfig.user_id == user_id
        ).first()
        
        if not config:
            raise ValueError("配置不存在")
        
        if "config_name" in data and data["config_name"].strip():
            config.config_name = data["config_name"].strip()
        
        if "config_data" in data:
            provider_info = self.PROVIDER_FIELDS.get(config.provider, {})
            new_data = data["config_data"]
            
            # 验证必填字段
            for field in provider_info.get("fields", []):
                if field["required"] and not new_data.get(field["key"], "").strip():
                    raise ValueError(f"{field['label']} 不能为空")
            
            config.config_data = new_data
            config.is_valid = None  # 修改密钥后重置验证状态
            config.last_tested_at = None
        
        self.db.commit()
        self.db.refresh(config)
        
        return self._serialize_api_config(config)
    
    def delete_api_config(self, user_id: int, config_id: int) -> bool:
        """删除 API 配置"""
        config = self.db.query(ApiConfig).filter(
            ApiConfig.id == config_id,
            ApiConfig.user_id == user_id
        ).first()
        
        if not config:
            raise ValueError("配置不存在")
        
        was_active = config.is_active
        provider = config.provider
        
        self.db.delete(config)
        self.db.commit()
        
        # 如果删除的是激活配置，自动激活同提供商最新的一个
        if was_active:
            next_config = self.db.query(ApiConfig).filter(
                ApiConfig.user_id == user_id,
                ApiConfig.provider == provider
            ).order_by(ApiConfig.created_at.desc()).first()
            
            if next_config:
                next_config.is_active = True
                self.db.commit()
        
        return True
    
    def activate_api_config(self, user_id: int, config_id: int) -> Dict[str, Any]:
        """激活指定 API 配置（同一提供商仅一个激活，不同提供商可同时激活）"""
        config = self.db.query(ApiConfig).filter(
            ApiConfig.id == config_id,
            ApiConfig.user_id == user_id
        ).first()
        
        if not config:
            raise ValueError("配置不存在")
        
        # 将同一提供商的其他配置取消激活
        self.db.query(ApiConfig).filter(
            ApiConfig.user_id == user_id,
            ApiConfig.provider == config.provider,
            ApiConfig.id != config_id
        ).update({"is_active": False})
        
        config.is_active = True
        self.db.commit()
        self.db.refresh(config)
        
        return self._serialize_api_config(config)
    
    def deactivate_api_config(self, user_id: int, config_id: int) -> Dict[str, Any]:
        """停用指定 API 配置"""
        config = self.db.query(ApiConfig).filter(
            ApiConfig.id == config_id,
            ApiConfig.user_id == user_id
        ).first()
        
        if not config:
            raise ValueError("配置不存在")
        
        config.is_active = False
        self.db.commit()
        self.db.refresh(config)
        
        return self._serialize_api_config(config)
    
    def toggle_service_type(self, user_id: int, provider_type: str, enabled: bool) -> None:
        """开启/关闭某类服务"""
        configs = self.db.query(ApiConfig).filter(
            ApiConfig.user_id == user_id,
            ApiConfig.provider_type == provider_type
        ).all()
        
        if not configs:
            raise ValueError(f"没有 {provider_type.upper()} 类型的配置")
        
        if enabled:
            # 开启：激活最近创建的那个
            has_active = any(c.is_active for c in configs)
            if not has_active:
                latest = sorted(configs, key=lambda c: c.created_at or c.id, reverse=True)[0]
                latest.is_active = True
        else:
            # 关闭：停用所有
            for c in configs:
                c.is_active = False
        
        self.db.commit()
    
    def _serialize_api_config(self, config: ApiConfig, mask: bool = True) -> Dict[str, Any]:
        """序列化 API 配置（默认掩码敏感字段）"""
        config_data = config.config_data or {}
        
        if mask:
            # 对敏感字段进行掩码处理
            masked_data = {}
            for key, value in config_data.items():
                if key in ("model", "oss_endpoint", "bucket_name", "ocr_url"):
                    masked_data[key] = value  # 非敏感字段不掩码
                elif isinstance(value, str) and len(value) > 6:
                    masked_data[key] = value[:3] + "*" * (len(value) - 6) + value[-3:]
                elif isinstance(value, str) and len(value) > 0:
                    masked_data[key] = "*" * len(value)
                else:
                    masked_data[key] = value
            display_data = masked_data
        else:
            display_data = config_data
        
        return {
            "id": config.id,
            "config_name": config.config_name,
            "provider_type": config.provider_type,
            "provider": config.provider,
            "provider_label": self.PROVIDER_FIELDS.get(config.provider, {}).get("label", config.provider),
            "config_data": display_data,
            "is_active": config.is_active,
            "is_valid": config.is_valid,
            "last_tested_at": config.last_tested_at.isoformat() if config.last_tested_at else None,
            "created_at": config.created_at.isoformat() if config.created_at else None,
            "updated_at": config.updated_at.isoformat() if config.updated_at else None,
        }
