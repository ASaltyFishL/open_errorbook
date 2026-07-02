"""
知识推理服务：基于标签关系进行三种推理
- 根因追溯（prerequisite）：学生在 B 上犯错，检查先修 A 是否也薄弱
- 混淆对比（confusable）：易混淆的知识点推荐对比练习
- 薄弱簇聚合（related）：多个关联知识点同时薄弱 = 系统性问题
"""
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, text

from app.database import (
    Tag, TagRelationship, Mistake, MistakeTag,
    LearningProgress, LearningRecord
)


class InferenceService:
    """基于预设标签关系的规则推理引擎"""

    # 薄弱判定阈值
    WEAK_MISTAKE_THRESHOLD = 2      # 错题 >= 2 视为薄弱
    WEAK_MASTERY_THRESHOLD = 0.4    # mastery_score < 0.4 视为薄弱
    ROOT_CAUSE_THRESHOLD = 3        # 错题 >= 3 才触发根因追溯
    CONFUSABLE_THRESHOLD = 2        # 错题 >= 2 触发混淆对比

    def __init__(self, db: Session):
        self.db = db

    # ------------------------------------------------------------------
    # 辅助方法
    # ------------------------------------------------------------------
    def _get_tag_mistake_count(self, tag_id: int, user_id: int) -> int:
        """获取用户在某标签上的未归档错题数"""
        return self.db.query(func.count(Mistake.id)).join(
            MistakeTag, Mistake.id == MistakeTag.mistake_id
        ).filter(
            MistakeTag.tag_id == tag_id,
            Mistake.user_id == user_id,
            Mistake.is_archived == False,
            Mistake.is_deleted == False
        ).scalar() or 0

    def _get_tag_mastery(self, tag_id: int, user_id: int) -> Optional[LearningProgress]:
        """获取用户在某标签上的学习进度"""
        return self.db.query(LearningProgress).filter(
            LearningProgress.user_id == user_id,
            LearningProgress.tag_id == tag_id
        ).first()

    def _get_user_weak_tags(self, user_id: int) -> List[Dict[str, Any]]:
        """获取用户所有薄弱标签（错题数 >= 阈值 或 掌握度低）"""
        # 查询用户关联的所有标签及错题数
        tag_stats = self.db.query(
            Tag,
            func.count(Mistake.id).label("mistake_count")
        ).join(
            MistakeTag, Tag.id == MistakeTag.tag_id
        ).join(
            Mistake, MistakeTag.mistake_id == Mistake.id
        ).filter(
            Mistake.user_id == user_id,
            Mistake.is_archived == False,
            Mistake.is_deleted == False
        ).group_by(Tag.id).all()

        weak_tags = []
        for tag, count in tag_stats:
            if count < self.WEAK_MISTAKE_THRESHOLD:
                continue
            progress = self._get_tag_mastery(tag.id, user_id)
            mastery_score = progress.mastery_score if progress else 0.0
            mastery_level = progress.mastery_level if progress else "陌生"
            # 已掌握的不算薄弱
            if mastery_level == "掌握" and mastery_score >= 0.7:
                continue
            weak_tags.append({
                "tag": tag,
                "mistake_count": count,
                "mastery_score": mastery_score,
                "mastery_level": mastery_level
            })
        return weak_tags

    def _get_relationships(self, tag_id: int, rel_type: str, direction: str = "outgoing") -> List[TagRelationship]:
        """获取某标签的指定类型关系"""
        if direction == "outgoing":
            return self.db.query(TagRelationship).filter(
                TagRelationship.source_tag_id == tag_id,
                TagRelationship.relationship_type == rel_type
            ).all()
        else:
            return self.db.query(TagRelationship).filter(
                TagRelationship.target_tag_id == tag_id,
                TagRelationship.relationship_type == rel_type
            ).all()

    # ------------------------------------------------------------------
    # 模式 1：根因追溯（prerequisite）
    # ------------------------------------------------------------------
    def infer_root_causes(self, user_id: int) -> List[Dict[str, Any]]:
        """
        反向追溯薄弱知识点的根因。
        如果 B 薄弱且 A→B 是先修关系：
          - A 也差 → A 是根因，优先补 A
          - A 无数据 → A 是隐性风险，建议诊断
          - A 表现好 → B 是独立问题，直接练 B
        """
        results = []
        weak_tags = self._get_user_weak_tags(user_id)
        seen_pairs = set()

        for item in weak_tags:
            tag = item["tag"]
            if item["mistake_count"] < self.ROOT_CAUSE_THRESHOLD:
                continue

            # 查找 A→tag 的先修关系（tag 是 target，A 是 source）
            prereqs = self._get_relationships(tag.id, "prerequisite", "incoming")

            for rel in prereqs:
                pair_key = (rel.source_tag_id, tag.id)
                if pair_key in seen_pairs:
                    continue
                seen_pairs.add(pair_key)

                source_tag = rel.source_tag
                source_count = self._get_tag_mistake_count(source_tag.id, user_id)
                source_progress = self._get_tag_mastery(source_tag.id, user_id)

                if source_count >= self.WEAK_MISTAKE_THRESHOLD:
                    # A 也差 → 根因在 A
                    results.append({
                        "type": "root_cause",
                        "weak_tag": {"id": tag.id, "name": tag.name},
                        "root_tag": {"id": source_tag.id, "name": source_tag.name},
                        "status": "root_weak",
                        "reason": rel.description or f"{source_tag.name}是{tag.name}的基础",
                        "suggestion": f"「{tag.name}」频繁出错，根因可能是「{source_tag.name}」基础不牢，建议先巩固",
                        "priority": "high",
                        "priority_tag_id": source_tag.id
                    })
                elif source_count == 0 and source_progress is None:
                    # A 无数据 → 隐性风险
                    results.append({
                        "type": "root_cause",
                        "weak_tag": {"id": tag.id, "name": tag.name},
                        "root_tag": {"id": source_tag.id, "name": source_tag.name},
                        "status": "no_data",
                        "reason": rel.description or f"{source_tag.name}是{tag.name}的基础",
                        "suggestion": f"「{tag.name}」出错较多，但「{source_tag.name}」还没练过，建议先做诊断",
                        "priority": "medium",
                        "priority_tag_id": source_tag.id
                    })
                # A 表现好 → 不生成建议，B 是独立问题

        # 按优先级排序：high > medium
        priority_order = {"high": 0, "medium": 1}
        results.sort(key=lambda x: priority_order.get(x["priority"], 9))
        return results

    # ------------------------------------------------------------------
    # 模式 2：混淆对比（confusable）
    # ------------------------------------------------------------------
    def infer_confusables(self, user_id: int) -> List[Dict[str, Any]]:
        """
        检测易混淆知识点，推荐对比练习。
        只要用户在 A 上错 >= 阈值，且 A↔B 是 confusable，就推荐对比。
        """
        results = []
        weak_tags = self._get_user_weak_tags(user_id)
        seen_pairs = set()

        for item in weak_tags:
            tag = item["tag"]
            if item["mistake_count"] < self.CONFUSABLE_THRESHOLD:
                continue

            confusables = self._get_relationships(tag.id, "confusable", "outgoing")

            for rel in confusables:
                pair_key = tuple(sorted([rel.source_tag_id, rel.target_tag_id]))
                if pair_key in seen_pairs:
                    continue
                seen_pairs.add(pair_key)

                target_tag = rel.target_tag
                target_count = self._get_tag_mistake_count(target_tag.id, user_id)

                results.append({
                    "type": "confusable",
                    "tag_a": {"id": tag.id, "name": tag.name, "mistake_count": item["mistake_count"]},
                    "tag_b": {"id": target_tag.id, "name": target_tag.name, "mistake_count": target_count},
                    "reason": rel.description or f"{tag.name}和{target_tag.name}容易混淆",
                    "suggestion": f"「{tag.name}」和「{target_tag.name}」容易混淆，建议对比练习",
                    "priority": "high" if target_count >= self.CONFUSABLE_THRESHOLD else "medium"
                })

        priority_order = {"high": 0, "medium": 1}
        results.sort(key=lambda x: priority_order.get(x["priority"], 9))
        return results

    # ------------------------------------------------------------------
    # 模式 3：薄弱簇聚合（related）
    # ------------------------------------------------------------------
    def infer_weak_clusters(self, user_id: int) -> List[Dict[str, Any]]:
        """
        检测多个关联且同时薄弱的知识点构成的簇。
        如果 A 和 B 都薄弱且有 related 关系 → 系统性问题。
        """
        results = []
        weak_tags = self._get_user_weak_tags(user_id)
        weak_tag_ids = {item["tag"].id for item in weak_tags}
        weak_tag_map = {item["tag"].id: item for item in weak_tags}

        # 构建薄弱标签之间的 related 关系图
        clusters_found = set()  # 避免重复

        for item in weak_tags:
            tag = item["tag"]
            relateds = self._get_relationships(tag.id, "related", "outgoing")

            for rel in relateds:
                target_id = rel.target_tag_id
                if target_id not in weak_tag_ids:
                    continue

                cluster_key = tuple(sorted([tag.id, target_id]))
                if cluster_key in clusters_found:
                    continue
                clusters_found.add(cluster_key)

                target_item = weak_tag_map[target_id]
                target_tag = target_item["tag"]

                # 找到它们共同的父标签或分类名
                parent_name = None
                if tag.parent_id and tag.parent_id == target_tag.parent_id:
                    parent = self.db.query(Tag).filter(Tag.id == tag.parent_id).first()
                    if parent:
                        parent_name = parent.name

                results.append({
                    "type": "weak_cluster",
                    "tags": [
                        {"id": tag.id, "name": tag.name, "mistake_count": item["mistake_count"]},
                        {"id": target_tag.id, "name": target_tag.name, "mistake_count": target_item["mistake_count"]}
                    ],
                    "cluster_name": parent_name or "关联知识点",
                    "reason": rel.description or f"{tag.name}和{target_tag.name}关联紧密",
                    "suggestion": f"「{tag.name}」和「{target_tag.name}」都是薄弱点，建议专项突破{parent_name or '该方向'}",
                    "priority": "high"
                })

        return results

    # ------------------------------------------------------------------
    # 综合推理入口
    # ------------------------------------------------------------------
    def get_all_insights(self, user_id: int) -> Dict[str, Any]:
        """获取所有推理结果，供推荐系统和前端使用"""
        root_causes = self.infer_root_causes(user_id)
        confusables = self.infer_confusables(user_id)
        weak_clusters = self.infer_weak_clusters(user_id)

        # 汇总需要优先练习的标签 ID（去重）
        priority_tag_ids = set()
        for rc in root_causes:
            priority_tag_ids.add(rc["priority_tag_id"])
        for cf in confusables:
            priority_tag_ids.add(cf["tag_a"]["id"])
            priority_tag_ids.add(cf["tag_b"]["id"])
        for wc in weak_clusters:
            for t in wc["tags"]:
                priority_tag_ids.add(t["id"])

        return {
            "root_causes": root_causes,
            "confusables": confusables,
            "weak_clusters": weak_clusters,
            "total_insights": len(root_causes) + len(confusables) + len(weak_clusters),
            "priority_tag_ids": list(priority_tag_ids)
        }

    def get_insight_summary(self, user_id: int) -> List[Dict[str, str]]:
        """获取精简的推理建议摘要（用于 Dashboard 展示）"""
        insights = self.get_all_insights(user_id)
        summaries = []

        for rc in insights["root_causes"][:3]:
            summaries.append({
                "type": "root_cause",
                "icon": "Connection",
                "message": rc["suggestion"],
                "priority": rc["priority"]
            })

        for cf in insights["confusables"][:3]:
            summaries.append({
                "type": "confusable",
                "icon": "Switch",
                "message": cf["suggestion"],
                "priority": cf["priority"]
            })

        for wc in insights["weak_clusters"][:2]:
            summaries.append({
                "type": "weak_cluster",
                "icon": "Operation",
                "message": wc["suggestion"],
                "priority": wc["priority"]
            })

        # 按优先级排序
        priority_order = {"high": 0, "medium": 1, "low": 2}
        summaries.sort(key=lambda x: priority_order.get(x["priority"], 9))

        return summaries
