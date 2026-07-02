from typing import List, Dict, Any, Set, Tuple
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import func, or_

from app.database import Mistake, Tag, MistakeTag, LearningProgress, LearningRecord, utcnow
from app.services.inference_service import InferenceService


class RecommendationService:
    def __init__(self, db: Session):
        self.db = db
        self.inference = InferenceService(db)

    def _preload_scoring_data(self, user_id: int, mistake_ids: List[int]) -> Dict[str, Any]:
        """批量预加载推荐评分所需的全部数据"""
        # 1. 批量获取所有错题的标签关联
        mistake_tags = self.db.query(
            MistakeTag.mistake_id, MistakeTag.tag_id
        ).filter(
            MistakeTag.mistake_id.in_(mistake_ids)
        ).all()

        # mistake_id -> [tag_id, ...]
        mistake_tag_map: Dict[int, List[int]] = {}
        all_tag_ids: Set[int] = set()
        for mt_mid, mt_tid in mistake_tags:
            mistake_tag_map.setdefault(mt_mid, []).append(mt_tid)
            all_tag_ids.add(mt_tid)

        # 2. 批量获取每个标签的错题数
        tag_mistake_counts: Dict[int, int] = {}
        if all_tag_ids:
            tag_counts = self.db.query(
                MistakeTag.tag_id,
                func.count(Mistake.id).label('cnt')
            ).join(
                Mistake, MistakeTag.mistake_id == Mistake.id
            ).filter(
                MistakeTag.tag_id.in_(all_tag_ids),
                Mistake.user_id == user_id,
                Mistake.is_archived == False,
                Mistake.is_deleted == False
            ).group_by(MistakeTag.tag_id).all()
            for tid, cnt in tag_counts:
                tag_mistake_counts[tid] = cnt

        # 3. 批量获取每道错题的最近学习记录
        from sqlalchemy import desc
        latest_records_sub = self.db.query(
            LearningRecord.mistake_id,
            func.max(LearningRecord.attempt_date).label('latest_date')
        ).filter(
            LearningRecord.user_id == user_id,
            LearningRecord.mistake_id.in_(mistake_ids)
        ).group_by(LearningRecord.mistake_id).subquery()

        latest_records = self.db.query(
            latest_records_sub.c.mistake_id,
            latest_records_sub.c.latest_date
        ).all()
        last_review_map: Dict[int, datetime] = {mid: ld for mid, ld in latest_records}

        # 4. 批量获取题型标签名称与对应错题数
        question_type_tag_map: Dict[int, List[str]] = {}
        type_count_map: Dict[str, int] = {}
        if mistake_ids:
            question_type_rows = self.db.query(
                MistakeTag.mistake_id,
                Tag.name
            ).join(
                Tag, Tag.id == MistakeTag.tag_id
            ).filter(
                MistakeTag.mistake_id.in_(mistake_ids),
                Tag.type == 'question_type'
            ).all()
            for mid, tag_name in question_type_rows:
                question_type_tag_map.setdefault(mid, []).append(tag_name)

        type_counts = self.db.query(
            Tag.name,
            func.count(func.distinct(Mistake.id)).label('cnt')
        ).join(
            MistakeTag, Tag.id == MistakeTag.tag_id
        ).join(
            Mistake, MistakeTag.mistake_id == Mistake.id
        ).filter(
            Mistake.user_id == user_id,
            Mistake.is_archived == False,
            Mistake.is_deleted == False,
            Tag.type == 'question_type'
        ).group_by(Tag.name).all()
        for tag_name, cnt in type_counts:
            type_count_map[tag_name] = cnt

        # 5. 批量获取所有标签的学习进度
        mastery_map: Dict[int, LearningProgress] = {}
        if all_tag_ids:
            progresses = self.db.query(LearningProgress).filter(
                LearningProgress.user_id == user_id,
                LearningProgress.tag_id.in_(all_tag_ids)
            ).all()
            for p in progresses:
                mastery_map[p.tag_id] = p

        return {
            "mistake_tag_map": mistake_tag_map,
            "tag_mistake_counts": tag_mistake_counts,
            "last_review_map": last_review_map,
            "question_type_tag_map": question_type_tag_map,
            "type_count_map": type_count_map,
            "mastery_map": mastery_map,
        }

    def _get_question_type_names(
        self,
        mistake: Mistake,
        preloaded: Dict[str, Any] = None
    ) -> List[str]:
        if preloaded:
            return preloaded.get("question_type_tag_map", {}).get(mistake.id, [])
        return [
            mt.tag.name
            for mt in getattr(mistake, "tags", [])
            if mt.tag and mt.tag.type == 'question_type'
        ]

    def calculate_mistake_score(
        self,
        mistake: Mistake,
        user_id: int,
        weights: Dict[str, float],
        preloaded: Dict[str, Any] = None
    ) -> float:
        """计算错题的推荐分数"""
        score = 0.0

        tag_ids = (preloaded or {}).get("mistake_tag_map", {}).get(mistake.id, []) if preloaded else None
        
        # 1. 知识点错题频率权重
        if weights.get("knowledge_frequency", 0) > 0:
            if preloaded and tag_ids is not None:
                for tid in tag_ids:
                    count = preloaded["tag_mistake_counts"].get(tid, 0)
                    frequency_score = min(count / 10, 1.0)
                    score += frequency_score * weights["knowledge_frequency"]
            else:
                tags = self.db.query(Tag).join(
                    MistakeTag, Tag.id == MistakeTag.tag_id
                ).filter(MistakeTag.mistake_id == mistake.id).all()
                for tag in tags:
                    tag_mistake_count = self.db.query(func.count(Mistake.id)).join(
                        MistakeTag, Mistake.id == MistakeTag.mistake_id
                    ).filter(
                        MistakeTag.tag_id == tag.id,
                        Mistake.user_id == user_id,
                        Mistake.is_archived == False,
                        Mistake.is_deleted == False
                    ).scalar() or 0
                    frequency_score = min(tag_mistake_count / 10, 1.0)
                    score += frequency_score * weights["knowledge_frequency"]
        
        # 2. 错因严重度权重
        if weights.get("error_severity", 0) > 0:
            difficulty = mistake.difficulty or 3
            severity_score = min(difficulty / 5, 1.0)
            score += severity_score * weights["error_severity"]
        
        # 3. 复习间隔权重
        if weights.get("review_interval", 0) > 0:
            if preloaded:
                last_date = preloaded["last_review_map"].get(mistake.id)
                if last_date:
                    days_since_review = (utcnow() - last_date).days
                    interval_score = min(days_since_review / 30, 1.0)
                    score += interval_score * weights["review_interval"]
                else:
                    score += 1.0 * weights["review_interval"]
            else:
                last_record = self.db.query(LearningRecord).filter(
                    LearningRecord.user_id == user_id, LearningRecord.mistake_id == mistake.id
                ).order_by(LearningRecord.attempt_date.desc()).first()
                if last_record:
                    days_since_review = (utcnow() - last_record.attempt_date).days
                    interval_score = min(days_since_review / 30, 1.0)
                    score += interval_score * weights["review_interval"]
                else:
                    score += 1.0 * weights["review_interval"]
        
        # 4. 题型重复率权重
        if weights.get("question_repetition", 0) > 0:
            question_type_names = self._get_question_type_names(mistake, preloaded)
            if question_type_names:
                repetition_scores = []
                for question_type_name in question_type_names:
                    if preloaded:
                        type_count = preloaded["type_count_map"].get(question_type_name, 0)
                    else:
                        type_count = self.db.query(func.count(func.distinct(Mistake.id))).join(
                            MistakeTag, Mistake.id == MistakeTag.mistake_id
                        ).join(
                            Tag, Tag.id == MistakeTag.tag_id
                        ).filter(
                            Mistake.user_id == user_id,
                            Mistake.is_archived == False,
                            Mistake.is_deleted == False,
                            Tag.type == 'question_type',
                            Tag.name == question_type_name
                        ).scalar() or 0
                    repetition_scores.append(min(type_count / 20, 1.0))
                if repetition_scores:
                    score += (sum(repetition_scores) / len(repetition_scores)) * weights["question_repetition"]
        
        # 5. 掌握程度权重
        if weights.get("mastery_level", 0) > 0:
            current_tag_ids = tag_ids if (preloaded and tag_ids is not None) else [
                t.id for t in self.db.query(Tag).join(MistakeTag, Tag.id == MistakeTag.tag_id).filter(MistakeTag.mistake_id == mistake.id).all()
            ]
            for tid in current_tag_ids:
                if preloaded:
                    progress = preloaded["mastery_map"].get(tid)
                else:
                    progress = self.db.query(LearningProgress).filter(
                        LearningProgress.user_id == user_id, LearningProgress.tag_id == tid
                    ).first()
                if progress:
                    if progress.mastery_level == "陌生":
                        mastery_score = 1.0
                    elif progress.mastery_level == "熟悉":
                        mastery_score = 0.5
                    else:
                        mastery_score = 0.1
                    score += mastery_score * weights["mastery_level"]
                else:
                    score += 0.8 * weights["mastery_level"]
        
        return score
    
    def get_recommended_mistakes(
        self,
        user_id: int,
        limit: int = 10,
        weights: Dict[str, float] = None,
        tag_name: str = None,
        min_difficulty: int = None,
        max_difficulty: int = None
    ) -> List[Dict[str, Any]]:
        """获取推荐的错题"""
        # 默认权重
        default_weights = {
            "knowledge_frequency": 0.25,
            "error_severity": 0.2,
            "review_interval": 0.25,
            "question_repetition": 0.15,
            "mastery_level": 0.15
        }
        
        if weights is None:
            weights = default_weights
        
        # 获取用户的所有未归档错题
        query = self.db.query(Mistake).filter(
            Mistake.user_id == user_id,
            Mistake.is_archived == False,
            Mistake.is_deleted == False
        )

        # 按标签名筛选
        if tag_name:
            tag_subq = self.db.query(MistakeTag.mistake_id).join(
                Tag, Tag.id == MistakeTag.tag_id
            ).filter(Tag.name == tag_name).subquery()
            query = query.filter(Mistake.id.in_(tag_subq))

        # 按难度范围筛选（NULL difficulty 视为匹配，不被过滤掉）
        if min_difficulty is not None:
            query = query.filter(
                or_(Mistake.difficulty.is_(None), Mistake.difficulty >= min_difficulty)
            )
        if max_difficulty is not None:
            query = query.filter(
                or_(Mistake.difficulty.is_(None), Mistake.difficulty <= max_difficulty)
            )

        mistakes = query.all()

        if not mistakes:
            return []

        # 批量预加载评分所需数据
        mistake_ids = [m.id for m in mistakes]
        preloaded = self._preload_scoring_data(user_id, mistake_ids)
        
        # 计算每个错题的推荐分数
        mistake_scores = []
        for mistake in mistakes:
            score = self.calculate_mistake_score(mistake, user_id, weights, preloaded=preloaded)
            mistake_scores.append((mistake, score))
        
        # 按分数排序，取前N个
        mistake_scores.sort(key=lambda x: x[1], reverse=True)
        recommended_mistakes = mistake_scores[:limit]
        
        # 构建返回结果
        result = []
        for mistake, score in recommended_mistakes:
            # 获取错题的标签
            tags = [tag.tag.name for tag in mistake.tags]
            
            result.append({
                "id": mistake.id,
                "question": mistake.question,
                "correct_answer": mistake.correct_answer,
                "options": mistake.options,
                "user_wrong_answer": mistake.user_wrong_answer,
                "analysis": mistake.analysis,
                "difficulty": mistake.difficulty,
                "image_path": mistake.image_path,
                "score": score,
                "tags": tags,
                "created_at": mistake.created_at.isoformat()
            })
        
        return result
    
    def get_recommended_mistakes_by_question_type(
        self,
        user_id: int,
        question_type: str,
        limit: int = 10,
        weights: Dict[str, float] = None
    ) -> List[Dict[str, Any]]:
        """按题型获取推荐的错题"""
        # 默认权重
        default_weights = {
            "knowledge_frequency": 0.25,
            "error_severity": 0.2,
            "review_interval": 0.25,
            "question_repetition": 0.15,
            "mastery_level": 0.15
        }
        
        if weights is None:
            weights = default_weights
        
        # 获取用户指定题型的未归档错题
        type_subq = self.db.query(MistakeTag.mistake_id).join(
            Tag, Tag.id == MistakeTag.tag_id
        ).filter(
            Tag.type == 'question_type',
            Tag.name == question_type
        ).subquery()

        mistakes = self.db.query(Mistake).filter(
            Mistake.user_id == user_id,
            Mistake.is_archived == False,
            Mistake.is_deleted == False,
            Mistake.id.in_(type_subq)
        ).all()

        if not mistakes:
            return []

        # 批量预加载评分所需数据
        mistake_ids = [m.id for m in mistakes]
        preloaded = self._preload_scoring_data(user_id, mistake_ids)
        
        # 计算每个错题的推荐分数
        mistake_scores = []
        for mistake in mistakes:
            score = self.calculate_mistake_score(mistake, user_id, weights, preloaded=preloaded)
            mistake_scores.append((mistake, score))
        
        # 按分数排序，取前N个
        mistake_scores.sort(key=lambda x: x[1], reverse=True)
        recommended_mistakes = mistake_scores[:limit]
        
        # 构建返回结果
        result = []
        for mistake, score in recommended_mistakes:
            # 获取错题的标签
            tags = [tag.tag.name for tag in mistake.tags]
            
            result.append({
                "id": mistake.id,
                "question": mistake.question,
                "correct_answer": mistake.correct_answer,
                "options": mistake.options,
                "user_wrong_answer": mistake.user_wrong_answer,
                "analysis": mistake.analysis,
                "difficulty": mistake.difficulty,
                "image_path": mistake.image_path,
                "score": score,
                "tags": tags,
                "created_at": mistake.created_at.isoformat()
            })
        
        return result
    
    def get_daily_recommendation(
        self,
        user_id: int,
        limit: int = 5
    ) -> List[Dict[str, Any]]:
        """获取每日推荐"""
        # 调整权重，更注重复习间隔和掌握程度
        daily_weights = {
            "knowledge_frequency": 0.2,
            "error_severity": 0.15,
            "review_interval": 0.3,
            "question_repetition": 0.1,
            "mastery_level": 0.25
        }
        
        return self.get_recommended_mistakes(user_id, limit, daily_weights)
    
    def get_weakness_recommendation(
        self,
        user_id: int,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """获取薄弱点推荐"""
        # 调整权重，更注重知识点频率和掌握程度
        weakness_weights = {
            "knowledge_frequency": 0.3,
            "error_severity": 0.2,
            "review_interval": 0.15,
            "question_repetition": 0.1,
            "mastery_level": 0.25
        }
        
        return self.get_recommended_mistakes(user_id, limit, weakness_weights)

    # ------------------------------------------------------------------
    # 推理增强推荐
    # ------------------------------------------------------------------
    def get_smart_recommendation(
        self,
        user_id: int,
        limit: int = 10
    ) -> Dict[str, Any]:
        """
        结合推理引擎的智能推荐：
        1. 先获取推理洞察（根因/混淆/簇）
        2. 根因追溯 → 优先推送先修知识点相关的错题
        3. 混淆对比 → 推送易混淆标签对的错题（穿插排列）
        4. 薄弱簇 → 推送簇内标签的错题
        5. 剩余名额用常规推荐补充
        """
        insights = self.inference.get_all_insights(user_id)
        priority_tag_ids = set(insights.get("priority_tag_ids", []))

        recommended = []
        used_ids = set()

        # --- 根因：推送先修知识点的错题 ---
        for rc in insights.get("root_causes", []):
            root_id = rc["priority_tag_id"]
            mistakes = self._get_mistakes_by_tag(user_id, root_id, exclude=used_ids, limit=2)
            for m in mistakes:
                m["inference_reason"] = rc["suggestion"]
                m["inference_type"] = "root_cause"
                recommended.append(m)
                used_ids.add(m["id"])

        # --- 混淆：推送两个标签的错题交替排列 ---
        for cf in insights.get("confusables", []):
            tag_a_id = cf["tag_a"]["id"]
            tag_b_id = cf["tag_b"]["id"]
            a_mistakes = self._get_mistakes_by_tag(user_id, tag_a_id, exclude=used_ids, limit=2)
            b_mistakes = self._get_mistakes_by_tag(user_id, tag_b_id, exclude=used_ids, limit=2)
            # 穿插排列
            for pair in zip(a_mistakes, b_mistakes):
                for m in pair:
                    m["inference_reason"] = cf["suggestion"]
                    m["inference_type"] = "confusable"
                    recommended.append(m)
                    used_ids.add(m["id"])
            # 处理长度不等的剩余
            remaining = a_mistakes[len(b_mistakes):] + b_mistakes[len(a_mistakes):]
            for m in remaining:
                m["inference_reason"] = cf["suggestion"]
                m["inference_type"] = "confusable"
                recommended.append(m)
                used_ids.add(m["id"])

        # --- 薄弱簇：推送簇内标签的错题 ---
        for wc in insights.get("weak_clusters", []):
            for tag_info in wc["tags"]:
                mistakes = self._get_mistakes_by_tag(user_id, tag_info["id"], exclude=used_ids, limit=1)
                for m in mistakes:
                    m["inference_reason"] = wc["suggestion"]
                    m["inference_type"] = "weak_cluster"
                    recommended.append(m)
                    used_ids.add(m["id"])

        # --- 不足的用常规推荐补充 ---
        if len(recommended) < limit:
            remaining_count = limit - len(recommended)
            regular = self.get_recommended_mistakes(user_id, limit=remaining_count + len(used_ids))
            for item in regular:
                if item["id"] not in used_ids and len(recommended) < limit:
                    item["inference_reason"] = None
                    item["inference_type"] = "regular"
                    recommended.append(item)
                    used_ids.add(item["id"])

        # 截断到 limit
        recommended = recommended[:limit]

        # 汇总推理建议摘要
        summaries = self.inference.get_insight_summary(user_id)

        return {
            "recommendations": recommended,
            "insights": summaries,
            "total_insights": insights["total_insights"]
        }

    def _get_mistakes_by_tag(
        self,
        user_id: int,
        tag_id: int,
        exclude: set = None,
        limit: int = 3
    ) -> List[Dict[str, Any]]:
        """获取某标签关联的未归档错题"""
        query = self.db.query(Mistake).join(
            MistakeTag, Mistake.id == MistakeTag.mistake_id
        ).filter(
            MistakeTag.tag_id == tag_id,
            Mistake.user_id == user_id,
            Mistake.is_archived == False,
            Mistake.is_deleted == False
        )

        if exclude:
            query = query.filter(Mistake.id.notin_(exclude))

        mistakes = query.order_by(Mistake.created_at.desc()).limit(limit).all()

        result = []
        for mistake in mistakes:
            tags = [mt.tag.name for mt in mistake.tags]
            result.append({
                "id": mistake.id,
                "question": mistake.question,
                "correct_answer": mistake.correct_answer,
                "options": mistake.options,
                "user_wrong_answer": mistake.user_wrong_answer,
                "analysis": mistake.analysis,
                "difficulty": mistake.difficulty,
                "image_path": mistake.image_path,
                "tags": tags,
                "created_at": mistake.created_at.isoformat()
            })
        return result
