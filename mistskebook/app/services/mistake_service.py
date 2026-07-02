import os
import shutil
from io import BytesIO
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import or_, func
from openpyxl import Workbook, load_workbook

from app.config.settings import AppSettings
from app.database import Mistake, MistakeTag, Tag, LearningRecord, utcnow
from app.services.ocr_service import OCRService
from app.services.ai_optimizer import AIOptimizer

# .env 基础配置（作为 fallback）
_base_settings = AppSettings.from_env()

class MistakeService:
    def __init__(self, db: Session):
        self.db = db

    EXPORT_HEADERS = [
        "id",
        "question",
        "correct_answer",
        "options",
        "user_wrong_answer",
        "analysis",
        "difficulty",
        "source",
        "created_at",
        "knowledge_tags",
        "question_type_tags",
        "error_reason_tags",
        "custom_tags",
        "tags",
    ]

    TAG_EXPORT_FIELDS = {
        "knowledge_point": "knowledge_tags",
        "question_type": "question_type_tags",
        "error_reason": "error_reason_tags",
        "custom": "custom_tags",
    }

    def _get_user_settings(self, user_id: int) -> AppSettings:
        """获取用户级别的 API 配置，覆盖 .env 默认值"""
        try:
            from app.services.config_service import ConfigService
            svc = ConfigService(self.db)
            return svc.build_user_settings(user_id, _base_settings)
        except Exception:
            return _base_settings
    
    def create_mistake(
        self,
        user_id: int,
        question: str,
        correct_answer: str,
        analysis: str = None,
        options: dict = None,
        user_wrong_answer: str = None,
        difficulty: int = 3,
        source: str = 'manual',
        image_path: str = None,
        tags: List[str] = None,
        auto_commit: bool = True,
        # 兼容旧参数
        answer: str = None,
        category: str = None
    ) -> Mistake:
        """创建错题"""
        # 兼容旧的answer参数
        if answer and not correct_answer:
            correct_answer = answer
        
        new_mistake = Mistake(
            user_id=user_id,
            question=question,
            correct_answer=correct_answer,
            analysis=analysis,
            options=options,
            user_wrong_answer=user_wrong_answer,
            difficulty=difficulty,
            source=source,
            image_path=image_path
        )
        
        self.db.add(new_mistake)
        try:
            self.db.flush()

            if tags:
                self.add_tags_to_mistake(
                    new_mistake.id,
                    tags,
                    user_id=user_id,
                    auto_commit=False,
                )

            if auto_commit:
                self.db.commit()
                self.db.refresh(new_mistake)
        except Exception:
            if auto_commit:
                self.db.rollback()
            raise
        
        return new_mistake

    @staticmethod
    def _normalize_tag_names(tags: List[str] | None) -> List[str]:
        if not tags:
            return []
        normalized = []
        seen = set()
        for tag in tags:
            name = str(tag or "").strip()
            if not name or name in seen:
                continue
            seen.add(name)
            normalized.append(name)
        return normalized

    @staticmethod
    def _join_excel_tags(tags: List[str]) -> str:
        return " | ".join(tags)

    @staticmethod
    def _split_excel_tags(value: Any) -> List[str]:
        if value is None:
            return []
        text = str(value).strip()
        if not text:
            return []
        return [item.strip() for item in text.split("|") if item.strip()]

    @staticmethod
    def _safe_json_dumps(value: Any) -> str:
        if value in (None, ""):
            return ""
        import json
        return json.dumps(value, ensure_ascii=False)

    @staticmethod
    def _safe_json_loads(value: Any) -> Any:
        if value in (None, ""):
            return None
        if isinstance(value, (dict, list)):
            return value
        import json
        return json.loads(value)

    def _serialize_mistake(self, mistake: Mistake) -> Dict[str, Any]:
        tag_groups = {
            "knowledge_point": [],
            "question_type": [],
            "error_reason": [],
            "custom": [],
        }
        all_tags = []

        for relation in mistake.tags:
            tag = relation.tag
            if not tag:
                continue
            tag_name = (tag.name or "").strip()
            if not tag_name:
                continue
            all_tags.append(tag_name)
            group = tag.type if tag.type in tag_groups else "custom"
            tag_groups[group].append(tag_name)

        return {
            "id": mistake.id,
            "question": mistake.question,
            "correct_answer": mistake.correct_answer,
            "options": mistake.options,
            "user_wrong_answer": mistake.user_wrong_answer,
            "analysis": mistake.analysis,
            "difficulty": mistake.difficulty,
            "source": mistake.source,
            "created_at": mistake.created_at.isoformat(),
            "knowledge_tags": self._normalize_tag_names(tag_groups["knowledge_point"]),
            "question_type_tags": self._normalize_tag_names(tag_groups["question_type"]),
            "error_reason_tags": self._normalize_tag_names(tag_groups["error_reason"]),
            "custom_tags": self._normalize_tag_names(tag_groups["custom"]),
            "tags": self._normalize_tag_names(all_tags),
        }

    def _build_excel_bytes(self, mistakes: List[Mistake]) -> bytes:
        workbook = Workbook()
        worksheet = workbook.active
        worksheet.title = "mistakes"
        worksheet.append(self.EXPORT_HEADERS)

        for mistake in mistakes:
            item = self._serialize_mistake(mistake)
            worksheet.append([
                item["id"],
                item["question"],
                item["correct_answer"],
                self._safe_json_dumps(item["options"]),
                item["user_wrong_answer"] or "",
                item["analysis"] or "",
                item["difficulty"],
                item["source"] or "",
                item["created_at"],
                self._join_excel_tags(item["knowledge_tags"]),
                self._join_excel_tags(item["question_type_tags"]),
                self._join_excel_tags(item["error_reason_tags"]),
                self._join_excel_tags(item["custom_tags"]),
                self._join_excel_tags(item["tags"]),
            ])

        output = BytesIO()
        workbook.save(output)
        return output.getvalue()

    def parse_excel_import(self, file_bytes: bytes) -> List[Dict[str, Any]]:
        workbook = load_workbook(filename=BytesIO(file_bytes), read_only=True, data_only=True)
        worksheet = workbook.active
        rows = list(worksheet.iter_rows(values_only=True))
        if not rows:
            return []

        headers = [str(cell).strip() if cell is not None else "" for cell in rows[0]]
        items: List[Dict[str, Any]] = []

        for row in rows[1:]:
            if not any(cell not in (None, "") for cell in row):
                continue
            row_data = {headers[idx]: row[idx] if idx < len(row) else None for idx in range(len(headers))}
            typed_tags = {
                tag_type: self._normalize_tag_names(
                    self._split_excel_tags(row_data.get(field_name))
                )
                for tag_type, field_name in self.TAG_EXPORT_FIELDS.items()
            }
            items.append({
                "question": row_data.get("question"),
                "correct_answer": row_data.get("correct_answer"),
                "options": self._safe_json_loads(row_data.get("options")),
                "user_wrong_answer": row_data.get("user_wrong_answer"),
                "analysis": row_data.get("analysis"),
                "difficulty": int(row_data.get("difficulty") or 3),
                "source": "manual",
                "tags": self._normalize_tag_names(
                    typed_tags["knowledge_point"]
                    + typed_tags["question_type"]
                    + typed_tags["error_reason"]
                    + typed_tags["custom"]
                ),
                "typed_tags": typed_tags,
            })

        return items

    def _ensure_tags_exist(self, user_id: int, tags: List[str], typed_tags: Dict[str, List[str]] | None = None) -> None:
        typed_tags = typed_tags or {}
        normalized_tags = self._normalize_tag_names(tags)
        normalized_typed_tags = {
            tag_type: self._normalize_tag_names(tag_names)
            for tag_type, tag_names in typed_tags.items()
            if tag_names
        }

        if not normalized_tags and not normalized_typed_tags:
            return

        existing_tags = self.db.query(Tag).filter(
            (Tag.user_id == user_id) | (Tag.user_id == None)
        ).all()

        tags_by_name: Dict[str, List[Tag]] = {}
        for tag in existing_tags:
            tags_by_name.setdefault(tag.name, []).append(tag)

        missing_tags = [tag for tag in normalized_tags if tag not in tags_by_name]
        if missing_tags:
            raise ValueError(f"标签不存在: {', '.join(missing_tags)}")

        for tag_type, tag_names in normalized_typed_tags.items():
            mismatched = []
            for tag_name in tag_names:
                matched_tags = tags_by_name.get(tag_name, [])
                if not matched_tags:
                    mismatched.append(tag_name)
                    continue
                if not any(tag.type == tag_type for tag in matched_tags):
                    actual_types = "/".join(sorted({tag.type or "custom" for tag in matched_tags}))
                    raise ValueError(f"标签类型不匹配: {tag_name} 应为 {tag_type}，当前为 {actual_types}")
            if mismatched:
                raise ValueError(f"标签不存在: {', '.join(mismatched)}")
    
    def get_mistake_by_id(self, mistake_id: int, user_id: int, include_deleted: bool = False) -> Optional[Mistake]:
        """根据ID获取错题"""
        query = self.db.query(Mistake).filter(
            Mistake.id == mistake_id,
            Mistake.user_id == user_id
        )
        if not include_deleted:
            query = query.filter(Mistake.is_deleted == False)
        return query.first()
    
    def get_mistakes_by_user(
        self,
        user_id: int,
        question_type: str = None,
        error_reason: str = None,
        difficulty: int = None,
        start_date: str = None,
        end_date: str = None,
        keyword: str = None,
        tag_name: str = None,
        is_archived: bool = False,
        page: int = 1,
        page_size: int = 20,
        # 兼容旧参数
        category: str = None
    ) -> dict:
        """获取用户的错题列表，返回 {items, total}"""
        query = self.db.query(Mistake).filter(
            Mistake.user_id == user_id,
            Mistake.is_archived == is_archived,
            Mistake.is_deleted == False
        )
        
        if question_type:
            type_subq = self.db.query(MistakeTag.mistake_id).join(Tag).filter(
                Tag.type == "question_type",
                Tag.name == question_type
            ).subquery()
            query = query.filter(Mistake.id.in_(type_subq))
        
        if difficulty:
            query = query.filter(Mistake.difficulty == difficulty)
        
        if keyword:
            like_pattern = f"%{keyword}%"
            query = query.filter(
                (Mistake.question.like(like_pattern)) |
                (Mistake.correct_answer.like(like_pattern)) |
                (Mistake.analysis.like(like_pattern))
            )
        
        if start_date:
            try:
                start_dt = datetime.fromisoformat(start_date.replace("Z", "+00:00")).replace(tzinfo=None)
                query = query.filter(Mistake.created_at >= start_dt)
            except (ValueError, AttributeError):
                pass
        
        if end_date:
            try:
                end_dt = datetime.fromisoformat(end_date.replace("Z", "+00:00")).replace(tzinfo=None)
                end_dt = end_dt + timedelta(days=1)
                query = query.filter(Mistake.created_at < end_dt)
            except (ValueError, AttributeError):
                pass
        
        if error_reason:
            reason_subq = self.db.query(MistakeTag.mistake_id).join(Tag).filter(
                Tag.type == "error_reason",
                Tag.name == error_reason
            ).subquery()
            query = query.filter(Mistake.id.in_(reason_subq))
        
        if tag_name:
            tag_subq = self.db.query(MistakeTag.mistake_id).join(Tag).filter(
                Tag.name == tag_name
            ).subquery()
            query = query.filter(Mistake.id.in_(tag_subq))
        
        # 先计总数再分页
        total = query.count()
        
        # 按创建时间倒序排列
        query = query.order_by(Mistake.created_at.desc())
        
        # 分页
        offset = (page - 1) * page_size
        items = query.offset(offset).limit(page_size).all()
        
        return {"items": items, "total": total}
    
    def update_mistake(
        self,
        mistake_id: int,
        user_id: int,
        question: str = None,
        correct_answer: str = None,
        analysis: str = None,
        options: dict = None,
        user_wrong_answer: str = None,
        difficulty: int = None,
        tags: List[str] = None,
        image_path: str = None,
        # 兼容旧参数
        answer: str = None,
        category: str = None
    ) -> Mistake:
        """更新错题"""
        mistake = self.get_mistake_by_id(mistake_id, user_id)
        if not mistake:
            raise ValueError("错题不存在")
        
        # 兼容旧的answer参数
        if answer and not correct_answer:
            correct_answer = answer
        
        if question:
            mistake.question = question
        if correct_answer:
            mistake.correct_answer = correct_answer
        if analysis:
            mistake.analysis = analysis
        if options is not None:
            mistake.options = options
        if user_wrong_answer is not None:
            mistake.user_wrong_answer = user_wrong_answer
        if difficulty is not None:
            mistake.difficulty = difficulty
        if image_path is not None:
            mistake.image_path = image_path if image_path != '' else None
        
        try:
            if tags is not None:
                self.db.query(MistakeTag).filter(
                    MistakeTag.mistake_id == mistake_id
                ).delete()
                self.add_tags_to_mistake(
                    mistake_id,
                    tags,
                    user_id=user_id,
                    auto_commit=False,
                )

            self.db.commit()
            self.db.refresh(mistake)
        except Exception:
            self.db.rollback()
            raise
        
        return mistake
    
    def delete_mistake(self, mistake_id: int, user_id: int) -> bool:
        """逻辑删除错题"""
        mistake = self.get_mistake_by_id(mistake_id, user_id)
        if not mistake:
            raise ValueError("错题不存在")

        mistake.is_deleted = True
        mistake.deleted_at = utcnow()
        mistake.is_archived = False
        try:
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        
        return True
    
    def archive_mistake(self, mistake_id: int, user_id: int) -> Mistake:
        """归档错题"""
        mistake = self.get_mistake_by_id(mistake_id, user_id)
        if not mistake:
            raise ValueError("错题不存在")
        
        mistake.is_archived = True
        try:
            self.db.commit()
            self.db.refresh(mistake)
        except Exception:
            self.db.rollback()
            raise
        
        return mistake
    
    def unarchive_mistake(self, mistake_id: int, user_id: int) -> Mistake:
        """取消归档错题"""
        mistake = self.get_mistake_by_id(mistake_id, user_id)
        if not mistake:
            raise ValueError("错题不存在")
        
        mistake.is_archived = False
        try:
            self.db.commit()
            self.db.refresh(mistake)
        except Exception:
            self.db.rollback()
            raise
        
        return mistake
    
    def search_mistakes(
        self,
        user_id: int,
        keyword: str,
        page: int = 1,
        page_size: int = 20
    ) -> List[Mistake]:
        """搜索错题"""
        query = self.db.query(Mistake).filter(
            Mistake.user_id == user_id,
            Mistake.is_archived == False,
            Mistake.is_deleted == False,
            or_(
                Mistake.question.contains(keyword),
                Mistake.correct_answer.contains(keyword),
                Mistake.analysis.contains(keyword)
            )
        )
        
        query = query.order_by(Mistake.created_at.desc())
        
        offset = (page - 1) * page_size
        return query.offset(offset).limit(page_size).all()
    
    def add_tags_to_mistake(self, mistake_id: int, tags: List[str], user_id: int = None, auto_commit: bool = True):
        """为错题添加标签"""
        try:
            for tag_name in self._normalize_tag_names(tags):
                # 先查找用户自己的标签或系统标签
                tag = self.db.query(Tag).filter(
                    Tag.name == tag_name,
                    (Tag.user_id == user_id) | (Tag.user_id == None)
                ).first()
                if not tag:
                    tag = Tag(name=tag_name, user_id=user_id)
                    self.db.add(tag)
                    self.db.flush()  # flush 而非 commit，保证事务原子性
                
                # 添加关联
                mistake_tag = MistakeTag(
                    mistake_id=mistake_id,
                    tag_id=tag.id
                )
                self.db.add(mistake_tag)

            if auto_commit:
                self.db.commit()
        except Exception:
            if auto_commit:
                self.db.rollback()
            raise
    
    def process_image_mistake(
        self,
        user_id: int,
        image_bytes: bytes,
        provider: str = "baidu",
        use_ai: bool = True,
        tags: List[str] = None,
        # 兼容旧参数
        category: str = None
    ) -> Dict[str, Any]:
        """处理图片错题"""
        # 获取用户级别的设置
        user_settings = self._get_user_settings(user_id)

        # 保存图片
        filename = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
        image_path = os.path.join(user_settings.upload_folder, filename)
        
        with open(image_path, "wb") as f:
            f.write(image_bytes)
        
        # OCR识别（使用用户配置）
        ocr_service = OCRService(user_settings)
        ocr_result = ocr_service.recognize_image(image_bytes, provider)
        if not ocr_result.get("success"):
            return {
                "success": False,
                "error": "OCR识别失败",
                "image_path": image_path
            }
        
        full_text = ocr_result.get("full_text", "")
        
        # AI优化（使用用户配置）
        optimized_text = full_text
        if use_ai:
            ai_optimizer = AIOptimizer(user_settings)
            optimized_text = ai_optimizer.optimize_text(full_text)
        
        # 分割题目和答案（简单实现，实际可能需要更复杂的逻辑）
        lines = optimized_text.split('\n')
        question = '\n'.join(lines[:-1]) if len(lines) > 1 else optimized_text
        correct_answer = lines[-1] if len(lines) > 1 else ""
        
        return {
            "success": True,
            "image_path": image_path,
            "ocr_text": full_text,
            "optimized_text": optimized_text,
            "question": question,
            "correct_answer": correct_answer,
            "source": "ocr"
        }
    
    def export_mistakes(
        self,
        user_id: int,
        format: str = "json",
        question_type: str = None
    ) -> Any:
        """导出错题（全量，不分页）"""
        query = self.db.query(Mistake).filter(
            Mistake.user_id == user_id,
            Mistake.is_archived == False,
            Mistake.is_deleted == False
        )
        if question_type:
            type_subq = self.db.query(MistakeTag.mistake_id).join(Tag).filter(
                Tag.type == "question_type",
                Tag.name == question_type
            ).subquery()
            query = query.filter(Mistake.id.in_(type_subq))
        
        mistakes = query.order_by(Mistake.created_at.desc()).all()
        
        if format == "json":
            return [self._serialize_mistake(m) for m in mistakes]

        if format == "xlsx":
            return self._build_excel_bytes(mistakes)
        
        # 其他格式支持
        return None

    def import_mistakes(self, user_id: int, items: list) -> Dict[str, Any]:
        """导入错题（从 JSON 数据）"""
        success_count = 0
        skip_count = 0
        errors = []

        for idx, item in enumerate(items):
            question = (item.get("question") or "").strip()
            correct_answer = (item.get("correct_answer") or item.get("answer") or "").strip()
            if not question or not correct_answer:
                skip_count += 1
                continue
            try:
                with self.db.begin_nested():
                    self._ensure_tags_exist(
                        user_id,
                        item.get("tags", []),
                        item.get("typed_tags"),
                    )
                    self.create_mistake(
                        user_id=user_id,
                        question=question,
                        correct_answer=correct_answer,
                        analysis=item.get("analysis"),
                        options=item.get("options"),
                        user_wrong_answer=item.get("user_wrong_answer"),
                        difficulty=item.get("difficulty", 3),
                        source=item.get("source", "manual"),
                        image_path=item.get("image_path"),
                        tags=item.get("tags", []),
                        auto_commit=False,
                    )
                self.db.commit()
                success_count += 1
            except Exception as e:
                errors.append(f"第{idx + 1}条: {str(e)}")

        return {
            "success_count": success_count,
            "skip_count": skip_count,
            "error_count": len(errors),
            "errors": errors[:10],
        }

    def get_dashboard_statistics(self, user_id: int) -> Dict[str, Any]:
        """获取仪表盘统计数据"""
        from app.database import LearningRecord
        
        # 总错题数（未归档）
        total_mistakes = self.db.query(Mistake).filter(
            Mistake.user_id == user_id,
            Mistake.is_archived == False,
            Mistake.is_deleted == False
        ).count()
        
        # 已解决的错题数（通过学习记录判断：最近一次答对的题目）
        # 获取每道题的最新学习记录
        from sqlalchemy import func, desc
        latest_records = self.db.query(
            LearningRecord.mistake_id,
            func.max(LearningRecord.attempt_date).label('latest_date')
        ).filter(
            LearningRecord.user_id == user_id
        ).group_by(LearningRecord.mistake_id).subquery()
        
        solved_count = self.db.query(LearningRecord).join(
            latest_records,
            (LearningRecord.mistake_id == latest_records.c.mistake_id) &
            (LearningRecord.attempt_date == latest_records.c.latest_date)
        ).filter(
            LearningRecord.user_id == user_id,
            LearningRecord.is_correct == True
        ).count()
        
        # 待解决的错题数
        pending_count = total_mistakes - solved_count
        
        # 标签分类数（用户的自定义标签 + 系统标签）
        tags_count = self.db.query(Tag).filter(
            or_(Tag.user_id == user_id, Tag.user_id == None)
        ).count()
        
        # 正确率（基于所有学习记录）
        total_attempts = self.db.query(LearningRecord).filter(
            LearningRecord.user_id == user_id
        ).count()
        
        correct_attempts = self.db.query(LearningRecord).filter(
            LearningRecord.user_id == user_id,
            LearningRecord.is_correct == True
        ).count()
        
        accuracy = round((correct_attempts / total_attempts * 100) if total_attempts > 0 else 0)
        
        # 标签分布（按错题数排序的前8个标签）
        tag_results = self.db.query(
            Tag.id,
            Tag.name,
            func.count(MistakeTag.mistake_id).label('count')
        ).join(MistakeTag, Tag.id == MistakeTag.tag_id).join(
            Mistake, MistakeTag.mistake_id == Mistake.id
        ).filter(
            Mistake.user_id == user_id,
            Mistake.is_archived == False,
            Mistake.is_deleted == False
        ).group_by(Tag.id, Tag.name).order_by(
            func.count(MistakeTag.mistake_id).desc()
        ).limit(8).all()

        colors = ['#409EFF', '#F56C6C', '#67C23A', '#E6A23C', '#909399', '#C71585', '#20B2AA', '#FF7F50']
        max_count = tag_results[0][2] if tag_results else 1
        tag_distribution = [
            {
                'subject': row[1],
                'count': row[2],
                'percent': round(row[2] / max_count * 100) if max_count > 0 else 0,
                'color': colors[i % len(colors)]
            }
            for i, row in enumerate(tag_results)
        ]

        # 本周新增错题数
        seven_days_ago = utcnow() - timedelta(days=7)
        weekly_new_mistakes = self.db.query(Mistake).filter(
            Mistake.user_id == user_id,
            Mistake.is_deleted == False,
            Mistake.created_at >= seven_days_ago
        ).count()

        return {
            "solved": solved_count,
            "pending": pending_count if pending_count >= 0 else 0,
            "tags": tags_count,
            "accuracy": accuracy,
            "total_mistakes": total_mistakes,
            "total_attempts": total_attempts,
            "tag_distribution": tag_distribution,
            "weekly_new_mistakes": weekly_new_mistakes
        }
    
    def get_analysis_statistics(
        self,
        user_id: int,
        start_date=None,
        end_date=None,
        question_type: str | None = None,
        error_reason: str | None = None,
    ) -> Dict[str, Any]:
        """获取数据分析统计

        支持按时间范围（错题 created_at）、题型标签和错因过滤：
        - start_date/end_date: datetime（naive，UTC）
        - question_type: 题型标签名（question_type 类型的 Tag.name）
        - error_reason: 错因标签名（error_reason 类型的 Tag.name）
        """
        from app.database import LearningRecord, LearningProgress
        from sqlalchemy import func
        from datetime import datetime, timedelta

        def _apply_mistake_filters(query):
            query = query.filter(
                Mistake.user_id == user_id,
                Mistake.is_archived == False,
                Mistake.is_deleted == False,
            )
            if question_type:
                query = query.filter(
                    Mistake.id.in_(
                        self.db.query(MistakeTag.mistake_id).join(
                            Tag, Tag.id == MistakeTag.tag_id
                        ).filter(Tag.type == 'question_type', Tag.name == question_type)
                    )
                )
            if start_date:
                query = query.filter(Mistake.created_at >= start_date)
            if end_date:
                query = query.filter(Mistake.created_at <= end_date)
            if error_reason:
                # 过滤出关联了指定错因标签的错题
                query = query.filter(
                    Mistake.id.in_(
                        self.db.query(MistakeTag.mistake_id).join(
                            Tag, Tag.id == MistakeTag.tag_id
                        ).filter(Tag.type == 'error_reason', Tag.name == error_reason)
                    )
                )
            return query
        
        # 1. 错题难度分布
        difficulty_distribution = []
        difficulty_names = {1: '非常简单', 2: '简单', 3: '中等', 4: '困难', 5: '非常困难'}
        for i in range(1, 6):
            q = self.db.query(Mistake)
            q = _apply_mistake_filters(q)
            count = q.filter(Mistake.difficulty == i).count()
            if count > 0:
                difficulty_distribution.append({
                    'name': difficulty_names.get(i, f'难度{i}'),
                    'value': count
                })
        
        # 2. 错题题型分布（基于 question_type 标签）
        type_distribution = []
        type_results = self.db.query(
            Tag.name,
            func.count(MistakeTag.mistake_id).label('count')
        ).join(
            MistakeTag, Tag.id == MistakeTag.tag_id
        ).join(
            Mistake, Mistake.id == MistakeTag.mistake_id
        )
        type_results = _apply_mistake_filters(type_results)
        type_results = type_results.filter(Tag.type == 'question_type').group_by(Tag.name).all()

        for question_type, count in type_results:
            type_distribution.append({
                'name': question_type or '未分类',
                'value': count
            })
        
        # 2.5 错因分布（基于标签的 error_reason 类型）
        error_reason_distribution = []

        # 将错题过滤条件应用到错因分布
        reason_query = self.db.query(
            Tag.name,
            func.count(MistakeTag.mistake_id).label('count')
        ).join(
            MistakeTag, Tag.id == MistakeTag.tag_id
        ).join(
            Mistake, Mistake.id == MistakeTag.mistake_id
        )
        reason_query = _apply_mistake_filters(reason_query)
        reason_results = reason_query.filter(Tag.type == 'error_reason').group_by(Tag.name).all()
        
        for reason_name, count in reason_results:
            error_reason_distribution.append({
                'name': reason_name,
                'value': count
            })
        
        # 3. 薄弱知识点（基于学习进度和标签）
        weak_points = []
        progress_list = self.db.query(LearningProgress).filter(
            LearningProgress.user_id == user_id
        ).order_by(LearningProgress.mastery_score.asc()).limit(10).all()
        
        for idx, progress in enumerate(progress_list, 1):
            tag = self.db.query(Tag).filter(Tag.id == progress.tag_id).first()
            if tag:
                # 统计该标签相关的错题数
                mistake_count = self.db.query(Mistake).join(
                    MistakeTag, Mistake.id == MistakeTag.mistake_id
                )
                mistake_count = _apply_mistake_filters(mistake_count)
                mistake_count = mistake_count.filter(MistakeTag.tag_id == tag.id).count()
                
                accuracy = round(progress.mastery_score * 100)
                weak_points.append({
                    'id': idx,
                    'knowledge': tag.name,
                    'subject': tag.type or '未分类',
                    'mistakeCount': mistake_count,
                    'accuracy': accuracy,
                    'masteryLevel': progress.mastery_level
                })
        
        # 4. 错题趋势（最近30天）
        trend_data = []
        effective_end = end_date or utcnow()
        effective_start = start_date or (effective_end - timedelta(days=30))

        # 最多统计 365 天，避免过大范围拖慢
        total_days = max(1, min(365, (effective_end.date() - effective_start.date()).days or 1))
        
        # 按天统计错题数量
        for i in range(total_days):
            current_date = effective_start + timedelta(days=i)
            next_date = current_date + timedelta(days=1)

            q = self.db.query(Mistake)
            q = _apply_mistake_filters(q)
            count = q.filter(
                Mistake.created_at >= current_date,
                Mistake.created_at < next_date,
            ).count()
            
            trend_data.append({
                'date': current_date.strftime('%Y-%m-%d'),
                'count': count
            })
        
        return {
            'difficulty_distribution': difficulty_distribution,
            'type_distribution': type_distribution,
            'error_reason_distribution': error_reason_distribution,
            'weak_points': weak_points,
            'trend_data': trend_data
        }

