from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import LearningProgress, LearningRecord, Mistake, Tag, MistakeTag, PracticeSession, utcnow

class LearningService:
    def __init__(self, db: Session):
        self.db = db
    
    def update_learning_progress(
        self,
        user_id: int,
        tag_id: int,
        is_correct: bool,
        time_spent: int = None
    ) -> LearningProgress:
        """更新学习进度"""
        # 获取或创建学习进度记录
        progress = self.db.query(LearningProgress).filter(
            LearningProgress.user_id == user_id,
            LearningProgress.tag_id == tag_id
        ).first()
        
        if not progress:
            progress = LearningProgress(
                user_id=user_id,
                tag_id=tag_id,
                mastery_level="陌生",
                mastery_score=0.0,
                review_count=0,
                correct_count=0
            )
            self.db.add(progress)
        
        # 更新复习次数
        progress.review_count += 1
        progress.last_reviewed_at = utcnow()
        
        # 更新掌握分数（基于正确率和答题时间）
        score_change = 0.1  # 每次答题的基础分数变化
        if is_correct:
            # 正确答题增加分数和计数
            progress.correct_count += 1
            if time_spent and time_spent < 30:
                score_change += 0.05  # 答题速度快额外加分
            progress.mastery_score = min(1.0, progress.mastery_score + score_change)
        else:
            # 错误答题减少分数
            progress.mastery_score = max(0.0, progress.mastery_score - score_change)
        
        # 更新掌握程度
        if progress.mastery_score >= 0.8:
            progress.mastery_level = "掌握"
        elif progress.mastery_score >= 0.4:
            progress.mastery_level = "熟悉"
        else:
            progress.mastery_level = "陌生"
        
        try:
            self.db.commit()
            self.db.refresh(progress)
        except Exception:
            self.db.rollback()
            raise
        return progress
    
    def record_learning_activity(
        self,
        user_id: int,
        mistake_id: int,
        is_correct: bool,
        user_answer: str = None,
        score: int = None,
        time_spent: int = None,
        session_id: int = None,

        answer: str = None
    ) -> LearningRecord:
        """记录学习活动"""
        
        if answer and not user_answer:
            user_answer = answer
        
        new_record = LearningRecord(
            user_id=user_id,
            mistake_id=mistake_id,
            is_correct=is_correct,
            user_answer=user_answer,
            score=score,
            time_spent=time_spent,
            session_id=session_id
        )
        
        self.db.add(new_record)
        try:
            self.db.commit()
            self.db.refresh(new_record)
        except Exception:
            self.db.rollback()
            raise
        
        # 更新相关标签的学习进度
        mistake = self.db.query(Mistake).filter(
            Mistake.id == mistake_id,
            Mistake.is_deleted == False
        ).first()
        if mistake:
            # 获取错题的标签 - 通过MistakeTag关联表查询
            mistake_tags = self.db.query(MistakeTag).filter(
                MistakeTag.mistake_id == mistake_id
            ).all()
            
            for mt in mistake_tags:
                self.update_learning_progress(user_id, mt.tag_id, is_correct, time_spent)
        
        return new_record
    
    def get_learning_progress(
        self,
        user_id: int,
        tag_id: int = None
    ) -> Optional[LearningProgress]:
        """获取学习进度"""
        query = self.db.query(LearningProgress).filter(
            LearningProgress.user_id == user_id
        )
        
        if tag_id:
            query = query.filter(LearningProgress.tag_id == tag_id)
            return query.first()
        
        return query.all()
    
    def get_learning_records(
        self,
        user_id: int,
        mistake_id: int = None,
        start_date: datetime = None,
        end_date: datetime = None,
        page: int = 1,
        page_size: int = 20
    ) -> List[LearningRecord]:
        """获取学习记录"""
        query = self.db.query(LearningRecord).filter(
            LearningRecord.user_id == user_id
        )
        
        if mistake_id:
            query = query.filter(LearningRecord.mistake_id == mistake_id)
        
        if start_date:
            query = query.filter(LearningRecord.attempt_date >= start_date)
        
        if end_date:
            query = query.filter(LearningRecord.attempt_date <= end_date)
        
        # 按时间倒序排列
        query = query.order_by(LearningRecord.attempt_date.desc())
        
        # 分页
        offset = (page - 1) * page_size
        return query.offset(offset).limit(page_size).all()
    
    def get_learning_statistics(
        self,
        user_id: int,
        days: int = 7
    ) -> Dict[str, Any]:
        """获取学习统计信息"""
        end_date = utcnow()
        start_date = end_date - timedelta(days=days)
        
        # 学习记录统计（不分页，取全部记录）
        records = self.get_learning_records(user_id, start_date=start_date, end_date=end_date, page_size=100000)
        total_attempts = len(records)
        correct_attempts = sum(1 for r in records if r.is_correct)
        accuracy = correct_attempts / total_attempts if total_attempts > 0 else 0
        
        # 知识点掌握情况
        progress_records = self.get_learning_progress(user_id)
        mastery_counts = {
            "陌生": 0,
            "熟悉": 0,
            "掌握": 0
        }
        
        for progress in progress_records:
            if progress.mastery_level in mastery_counts:
                mastery_counts[progress.mastery_level] += 1
        
        # 每日学习数据
        daily_data = []
        current_date = start_date
        while current_date <= end_date:
            next_date = current_date + timedelta(days=1)
            day_records = [r for r in records if 
                          current_date <= r.attempt_date < next_date]
            day_correct = sum(1 for r in day_records if r.is_correct)
            
            daily_data.append({
                "date": current_date.strftime("%Y-%m-%d"),
                "attempts": len(day_records),
                "correct": day_correct,
                "accuracy": day_correct / len(day_records) if day_records else 0
            })
            
            current_date = next_date
        
        return {
            "total_attempts": total_attempts,
            "correct_attempts": correct_attempts,
            "accuracy": accuracy,
            "mastery_distribution": mastery_counts,
            "daily_data": daily_data,
            "days_analyzed": days
        }
    
    def get_review_schedule(
        self,
        user_id: int,
        days_ahead: int = 7
    ) -> List[Dict[str, Any]]:
        """获取复习计划"""
        # 基于艾宾浩斯遗忘曲线的复习计划
        schedule = []
        today = utcnow().date()
        
        # 获取需要复习的知识点
        progress_records = self.get_learning_progress(user_id)
        for progress in progress_records:
            if progress.last_reviewed_at:
                last_review_date = progress.last_reviewed_at.date()
                # 计算下次复习时间（基于掌握程度）
                if progress.mastery_level == "陌生":
                    next_review_days = 1
                elif progress.mastery_level == "熟悉":
                    next_review_days = 3
                else:  # 掌握
                    next_review_days = 7
                
                next_review_date = last_review_date + timedelta(days=next_review_days)
                
                # 检查是否在计划范围内
                days_until_review = (next_review_date - today).days
                if days_until_review >= days_ahead:
                    continue
                # 已过期的也要包含（days_until_review < 0）
            else:
                # 从未复习过的知识点，优先级最高，今天就需要复习
                next_review_date = today
                days_until_review = 0
            
            # 获取相关的错题
            tag = self.db.query(Tag).filter(Tag.id == progress.tag_id).first()
            if tag:
                mistakes = self.db.query(Mistake).join(
                    MistakeTag, Mistake.id == MistakeTag.mistake_id
                ).filter(
                    MistakeTag.tag_id == tag.id,
                    Mistake.user_id == user_id,
                    Mistake.is_archived == False,
                    Mistake.is_deleted == False
                ).all()
                
                if mistakes:
                    schedule.append({
                        "date": next_review_date.strftime("%Y-%m-%d") if isinstance(next_review_date, datetime) else str(next_review_date),
                        "days_until": days_until_review,
                        "tag_id": tag.id,
                        "tag_name": tag.name,
                        "mastery_level": progress.mastery_level,
                        "mistake_count": len(mistakes),
                        "priority": 0 if not progress.last_reviewed_at else (1 if progress.mastery_level == "陌生" else 2 if progress.mastery_level == "熟悉" else 3)
                    })
        
        # 按日期和优先级排序
        schedule.sort(key=lambda x: (x["date"], x["priority"]))
        
        return schedule

    def get_recent_activities(self, user_id: int, limit: int = 10) -> list:
        """获取最近学习活动（练习记录 + 最近添加的错题）"""
        activities = []

        # 最近的练习记录 - 预加载关联的 Mistake 避免 N+1
        recent_records = self.db.query(LearningRecord).filter(
            LearningRecord.user_id == user_id
        ).order_by(LearningRecord.attempt_date.desc()).limit(limit).all()

        # 批量获取关联的 mistake_ids
        mistake_ids = [r.mistake_id for r in recent_records]
        if mistake_ids:
            mistakes_map = {
                m.id: m for m in self.db.query(Mistake).filter(Mistake.id.in_(mistake_ids)).all()
            }
        else:
            mistakes_map = {}

        for record in recent_records:
            mistake = mistakes_map.get(record.mistake_id)
            question_preview = (mistake.question[:30] + '...') if mistake and len(mistake.question) > 30 else (mistake.question if mistake else '未知题目')
            activities.append({
                'id': f'lr_{record.id}',
                'type': 'correct' if record.is_correct else 'practice',
                'typeText': '回答正确' if record.is_correct else '练习错误',
                'content': f'练习了错题：{question_preview}',
                'time': record.attempt_date.isoformat()
            })

        # 最近添加的错题
        recent_mistakes = self.db.query(Mistake).filter(
            Mistake.user_id == user_id,
            Mistake.is_deleted == False
        ).order_by(Mistake.created_at.desc()).limit(limit).all()

        for mistake in recent_mistakes:
            question_preview = (mistake.question[:30] + '...') if len(mistake.question) > 30 else mistake.question
            activities.append({
                'id': f'm_{mistake.id}',
                'type': 'add',
                'typeText': '添加错题',
                'content': f'添加了错题：{question_preview}',
                'time': mistake.created_at.isoformat()
            })

        # 按时间倒序，取前 limit 条
        activities.sort(key=lambda x: x['time'], reverse=True)
        return activities[:limit]

    # =====================================================
    # 练习场次（PracticeSession）管理
    # =====================================================

    def create_practice_session(
        self,
        user_id: int,
        title: str = None,
        practice_type: str = 'custom',
        total_count: int = 0
    ) -> PracticeSession:
        """创建一次新的练习场次"""
        session = PracticeSession(
            user_id=user_id,
            title=title,
            practice_type=practice_type,
            total_count=total_count,
            correct_count=0,
            status='in_progress'
        )
        self.db.add(session)
        try:
            self.db.commit()
            self.db.refresh(session)
        except Exception:
            self.db.rollback()
            raise
        return session

    def complete_practice_session(
        self,
        session_id: int,
        user_id: int,
        correct_count: int = None,
        total_time_spent: int = None
    ) -> Optional[PracticeSession]:
        """完成一次练习场次"""
        session = self.db.query(PracticeSession).filter(
            PracticeSession.id == session_id,
            PracticeSession.user_id == user_id
        ).first()
        if not session:
            return None

        session.status = 'completed'
        session.end_time = utcnow()
        if correct_count is not None:
            session.correct_count = correct_count
        if total_time_spent is not None:
            session.total_time_spent = total_time_spent

        # 从关联记录统计实际数量
        record_count = self.db.query(func.count(LearningRecord.id)).filter(
            LearningRecord.session_id == session_id
        ).scalar() or 0
        if record_count > 0:
            session.total_count = record_count

        try:
            self.db.commit()
            self.db.refresh(session)
        except Exception:
            self.db.rollback()
            raise
        return session

    def get_practice_sessions(
        self,
        user_id: int,
        page: int = 1,
        page_size: int = 10,
        status: str = None
    ) -> Dict[str, Any]:
        """获取练习场次列表（分页），返回含总数"""
        query = self.db.query(PracticeSession).filter(
            PracticeSession.user_id == user_id
        )
        if status:
            query = query.filter(PracticeSession.status == status)

        total = query.count()
        sessions = query.order_by(
            PracticeSession.start_time.desc()
        ).offset((page - 1) * page_size).limit(page_size).all()

        items = []
        for s in sessions:
            accuracy = round(s.correct_count / s.total_count * 100) if s.total_count > 0 else 0
            items.append({
                'id': s.id,
                'title': s.title or self._session_default_title(s),
                'practice_type': s.practice_type,
                'start_time': s.start_time.isoformat() if s.start_time else None,
                'end_time': s.end_time.isoformat() if s.end_time else None,
                'total_count': s.total_count,
                'correct_count': s.correct_count,
                'accuracy': accuracy,
                'total_time_spent': s.total_time_spent,
                'status': s.status,
            })
        return {'items': items, 'total': total, 'page': page, 'page_size': page_size}

    def get_practice_session_detail(
        self,
        session_id: int,
        user_id: int
    ) -> Optional[Dict[str, Any]]:
        """获取练习场次详情（含每道题的作答记录）"""
        session = self.db.query(PracticeSession).filter(
            PracticeSession.id == session_id,
            PracticeSession.user_id == user_id
        ).first()
        if not session:
            return None

        records = self.db.query(LearningRecord).filter(
            LearningRecord.session_id == session_id
        ).order_by(LearningRecord.attempt_date.asc()).all()

        # 批量获取关联的错题
        mistake_ids = [r.mistake_id for r in records]
        mistakes_map = {}
        if mistake_ids:
            mistakes_map = {
                m.id: m for m in self.db.query(Mistake).filter(Mistake.id.in_(mistake_ids)).all()
            }

        record_items = []
        for r in records:
            m = mistakes_map.get(r.mistake_id)
            record_items.append({
                'id': r.id,
                'mistake_id': r.mistake_id,
                'question': m.question if m else '已删除的题目',
                'correct_answer': m.correct_answer if m else '',
                'analysis': m.analysis if m else '',
                'difficulty': m.difficulty if m else 0,
                'user_answer': r.user_answer,
                'is_correct': r.is_correct,
                'time_spent': r.time_spent,
                'attempt_date': r.attempt_date.isoformat() if r.attempt_date else None,
            })

        accuracy = round(session.correct_count / session.total_count * 100) if session.total_count > 0 else 0
        return {
            'id': session.id,
            'title': session.title or self._session_default_title(session),
            'practice_type': session.practice_type,
            'start_time': session.start_time.isoformat() if session.start_time else None,
            'end_time': session.end_time.isoformat() if session.end_time else None,
            'total_count': session.total_count,
            'correct_count': session.correct_count,
            'accuracy': accuracy,
            'total_time_spent': session.total_time_spent,
            'status': session.status,
            'records': record_items,
        }

    @staticmethod
    def _session_default_title(session: PracticeSession) -> str:
        """生成默认练习标题"""
        type_map = {
            'daily': '每日推荐练习',
            'review': '复习练习',
            'weakness': '薄弱点强化',
            'custom': '自定义练习',
        }
        prefix = type_map.get(session.practice_type, '练习')
        if session.start_time:
            return f"{prefix} - {session.start_time.strftime('%m/%d %H:%M')}"
        return prefix
