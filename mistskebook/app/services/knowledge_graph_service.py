from typing import Dict, List, Any
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import Tag, MistakeTag, Mistake, LearningProgress


class KnowledgeGraphService:
    def __init__(self, db: Session):
        self.db = db

    # 标签类型映射
    TAG_TYPE_NAMES = {
        'knowledge_point': '知识点',
        'question_type': '题型',
        'error_reason': '错因',
        'custom': '自定义'
    }

    # 标签类型颜色（与掌握程度颜色区分开）
    TAG_TYPE_COLORS = {
        'knowledge_point': '#3B82F6',
        'question_type': '#0EA5E9',
        'error_reason': '#F97316',
        'custom': '#64748B'
    }

    # 掌握程度颜色
    MASTERY_COLORS = {
        '陌生': '#F56C6C',
        '熟悉': '#E6A23C',
        '掌握': '#67C23A'
    }

    def _get_user_mistake_count(self, user_id: int) -> int:
        """获取用户未归档错题总数"""
        return self.db.query(func.count(Mistake.id)).filter(
            Mistake.user_id == user_id,
            Mistake.is_archived == False,
            Mistake.is_deleted == False
        ).scalar() or 0

    def _get_tag_mistake_count(self, tag_id: int, user_id: int) -> int:
        """获取某标签关联的用户错题数"""
        return self.db.query(func.count(Mistake.id)).join(
            MistakeTag, Mistake.id == MistakeTag.mistake_id
        ).filter(
            MistakeTag.tag_id == tag_id,
            Mistake.user_id == user_id,
            Mistake.is_archived == False,
            Mistake.is_deleted == False
        ).scalar() or 0

    # ------------------------------------------------------------------
    # 预置知识树（数据不足时降级）
    # ------------------------------------------------------------------
    def _build_preset_tree(self) -> Dict[str, Any]:
        """构建系统预置知识树"""
        nodes = []
        links = []
        categories = []

        all_tags = self.db.query(Tag).filter(Tag.user_id == None).all()
        if not all_tags:
            return {"nodes": [], "links": [], "categories": [], "is_preset": True, "hint": None}

        type_groups = {}
        for tag in all_tags:
            type_groups.setdefault(tag.type, []).append(tag)

        cat_idx = 0
        for tag_type, tags in type_groups.items():
            type_name = self.TAG_TYPE_NAMES.get(tag_type, tag_type)
            type_color = self.TAG_TYPE_COLORS.get(tag_type, '#909399')
            categories.append({"name": type_name, "itemStyle": {"color": type_color}})

            children_map = {}
            for t in tags:
                if t.parent_id is not None:
                    children_map.setdefault(t.parent_id, []).append(t)

            parents = [t for t in tags if t.parent_id is None]

            for parent in parents:
                pid = f"tag_{parent.id}"
                nodes.append({
                    "id": pid, "name": parent.name, "symbolSize": 36,
                    "category": cat_idx,
                    "itemStyle": {"color": type_color, "opacity": 0.85},
                    "label": {"show": True, "fontSize": 12, "fontWeight": "bold"},
                    "tagId": parent.id, "tagType": parent.type, "isParent": True,
                    "mistakeCount": 0, "masteryLevel": "陌生", "masteryScore": 0, "reviewCount": 0
                })

                for child in children_map.get(parent.id, []):
                    cid = f"tag_{child.id}"
                    nodes.append({
                        "id": cid, "name": child.name, "symbolSize": 20,
                        "category": cat_idx,
                        "itemStyle": {"color": type_color, "opacity": 0.55},
                        "label": {"show": True, "fontSize": 10},
                        "tagId": child.id, "tagType": child.type, "isParent": False,
                        "mistakeCount": 0, "masteryLevel": "陌生", "masteryScore": 0, "reviewCount": 0
                    })
                    links.append({
                        "source": pid, "target": cid,
                        "lineStyle": {"width": 1.5, "color": type_color, "opacity": 0.35}
                    })

            cat_idx += 1

        return {"nodes": nodes, "links": links, "categories": categories, "is_preset": True, "hint": None}

    # ------------------------------------------------------------------
    # 主构建方法
    # ------------------------------------------------------------------
    def build_knowledge_graph(self, user_id: int) -> Dict[str, Any]:
        """构建三层知识图谱：分类节点 - 父标签 - 子标签"""

        user_mistake_count = self._get_user_mistake_count(user_id)

        if user_mistake_count < 3:
            result = self._build_preset_tree()
            result["hint"] = "录入更多错题可解锁个性化知识图谱"
            return result

        nodes = []
        links = []

        # 1. 分类节点（第一层）
        tag_types = self.db.query(Tag.type).join(
            MistakeTag, Tag.id == MistakeTag.tag_id
        ).join(
            Mistake, MistakeTag.mistake_id == Mistake.id
        ).filter(
            Mistake.user_id == user_id,
            Mistake.is_archived == False,
            Mistake.is_deleted == False
        ).group_by(Tag.type).all()

        type_nodes = {}
        categories = []

        for idx, (tag_type,) in enumerate(tag_types):
            type_id = f"type_{tag_type}"
            type_name = self.TAG_TYPE_NAMES.get(tag_type, tag_type)
            type_color = self.TAG_TYPE_COLORS.get(tag_type, '#909399')

            type_nodes[tag_type] = type_id
            categories.append({"name": type_name, "itemStyle": {"color": type_color}})

            nodes.append({
                "id": type_id, "name": type_name, "symbolSize": 52,
                "category": idx,
                "itemStyle": {"color": type_color},
                "label": {"show": True, "fontSize": 14, "fontWeight": "bold"}
            })

        # 2. 用户实际使用的标签
        user_tags = self.db.query(Tag).join(
            MistakeTag, Tag.id == MistakeTag.tag_id
        ).join(
            Mistake, MistakeTag.mistake_id == Mistake.id
        ).filter(
            Mistake.user_id == user_id,
            Mistake.is_archived == False,
            Mistake.is_deleted == False
        ).group_by(Tag.id).all()

        user_tag_ids = {t.id for t in user_tags}

        # 补充缺失的父标签
        parent_ids_to_add = set()
        for tag in user_tags:
            if tag.parent_id and tag.parent_id not in user_tag_ids:
                parent_ids_to_add.add(tag.parent_id)

        extra_parents = []
        if parent_ids_to_add:
            extra_parents = self.db.query(Tag).filter(Tag.id.in_(parent_ids_to_add)).all()

        all_tags = list(user_tags) + extra_parents
        all_tag_ids = [t.id for t in all_tags]

        # ---- 批量预加载：标签错题数 & 学习进度 ----
        tag_mistake_counts: Dict[int, int] = {}
        if all_tag_ids:
            counts = self.db.query(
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
            for tid, cnt in counts:
                tag_mistake_counts[tid] = cnt

        progress_map: Dict[int, LearningProgress] = {}
        if all_tag_ids:
            progresses = self.db.query(LearningProgress).filter(
                LearningProgress.user_id == user_id,
                LearningProgress.tag_id.in_(all_tag_ids)
            ).all()
            for p in progresses:
                progress_map[p.tag_id] = p

        # 3. 构建节点
        tag_id_map = {}

        for tag in all_tags:
            mistake_count = tag_mistake_counts.get(tag.id, 0)

            progress = progress_map.get(tag.id)
            mastery_level = progress.mastery_level if progress else "陌生"
            mastery_score = progress.mastery_score if progress else 0.0
            review_count = progress.review_count if progress else 0

            is_parent = any(t.parent_id == tag.id for t in all_tags)

            # 节点大小：父标签更大，子标签按错题数缩放
            if is_parent:
                child_total = sum(
                    tag_mistake_counts.get(t.id, 0)
                    for t in all_tags if t.parent_id == tag.id
                )
                symbol_size = max(30, min(52, 28 + (mistake_count + child_total) * 2))
            else:
                symbol_size = max(16, min(40, 14 + mistake_count * 4))

            node_color = self.MASTERY_COLORS.get(mastery_level, '#909399')
            node_id = f"tag_{tag.id}"
            tag_id_map[tag.id] = node_id

            cat_index = list(type_nodes.keys()).index(tag.type) if tag.type in type_nodes else 0

            nodes.append({
                "id": node_id, "name": tag.name, "symbolSize": symbol_size,
                "category": cat_index,
                "itemStyle": {"color": node_color},
                "label": {
                    "show": True,
                    "fontSize": 12 if is_parent else 10,
                    "fontWeight": "bold" if is_parent else "normal"
                },
                "tagId": tag.id, "tagType": tag.type, "isParent": is_parent,
                "mistakeCount": mistake_count,
                "masteryLevel": mastery_level,
                "masteryScore": round(mastery_score, 2),
                "reviewCount": review_count
            })

            # 4. 层级边
            if tag.parent_id is None and tag.type in type_nodes:
                links.append({
                    "source": type_nodes[tag.type], "target": node_id,
                    "lineStyle": {"width": 2, "color": self.TAG_TYPE_COLORS.get(tag.type, '#ddd'), "opacity": 0.5}
                })
            elif tag.parent_id and tag.parent_id in tag_id_map:
                links.append({
                    "source": tag_id_map[tag.parent_id], "target": node_id,
                    "lineStyle": {"width": 1.5, "color": self.TAG_TYPE_COLORS.get(tag.type, '#ddd'), "opacity": 0.45}
                })

        # 5. 共现关联边（批量查询优化）
        edge_set = set()
        leaf_tags = [t for t in all_tags if not any(c.parent_id == t.id for c in all_tags)]
        leaf_tag_ids = [t.id for t in leaf_tags if t.id in tag_id_map]

        if leaf_tag_ids:
            # 批量查询：所有叶子标签的 mistake_id 列表
            tag_mistakes = self.db.query(
                MistakeTag.tag_id, MistakeTag.mistake_id
            ).join(
                Mistake, MistakeTag.mistake_id == Mistake.id
            ).filter(
                MistakeTag.tag_id.in_(leaf_tag_ids),
                Mistake.user_id == user_id,
                Mistake.is_archived == False,
                Mistake.is_deleted == False
            ).all()

            # tag_id -> set of mistake_ids
            tag_mistake_map: Dict[int, set] = {}
            for tid, mid in tag_mistakes:
                tag_mistake_map.setdefault(tid, set()).add(mid)

            # 计算标签间共现权重
            tag_id_list = list(tag_mistake_map.keys())
            for i in range(len(tag_id_list)):
                for j in range(i + 1, len(tag_id_list)):
                    tid_a = tag_id_list[i]
                    tid_b = tag_id_list[j]
                    shared = tag_mistake_map[tid_a] & tag_mistake_map[tid_b]
                    if not shared:
                        continue
                    weight = len(shared)
                    edge_key = tuple(sorted([tid_a, tid_b]))
                    if edge_key in edge_set:
                        continue
                    edge_set.add(edge_key)
                    line_width = min(4, max(1, 0.5 + weight * 0.8))
                    links.append({
                        "source": tag_id_map[tid_a],
                        "target": tag_id_map[tid_b],
                        "lineStyle": {
                            "width": line_width,
                            "color": "#b0b0b0",
                            "curveness": 0.25,
                            "type": "dashed" if weight < 2 else "solid"
                        }
                    })

        return {
            "nodes": nodes, "links": links, "categories": categories,
            "is_preset": False, "hint": None
        }

    # ------------------------------------------------------------------
    # 统计
    # ------------------------------------------------------------------
    def get_knowledge_stats(self, user_id: int) -> Dict[str, Any]:
        """获取知识图谱统计信息"""
        total_tags = self.db.query(func.count(Tag.id)).join(
            MistakeTag, Tag.id == MistakeTag.tag_id
        ).join(
            Mistake, MistakeTag.mistake_id == Mistake.id
        ).filter(
            Mistake.user_id == user_id,
            Mistake.is_archived == False,
            Mistake.is_deleted == False
        ).group_by(Tag.id).count()

        mastery_stats = self.db.query(
            LearningProgress.mastery_level,
            func.count(LearningProgress.id).label("count")
        ).filter(
            LearningProgress.user_id == user_id
        ).group_by(LearningProgress.mastery_level).all()

        weak_tags = self.db.query(Tag).join(
            LearningProgress, Tag.id == LearningProgress.tag_id
        ).filter(
            LearningProgress.user_id == user_id,
            LearningProgress.mastery_level.in_(["陌生", "熟悉"])
        ).order_by(
            LearningProgress.mastery_score.asc()
        ).limit(5).all()

        return {
            "total_tags": total_tags,
            "mastery_distribution": [{"level": s.mastery_level, "count": s.count} for s in mastery_stats],
            "weak_tags": [{"id": t.id, "name": t.name, "type": t.type} for t in weak_tags]
        }
