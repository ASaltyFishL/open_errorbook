from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func, case

from app.database import Tag, MistakeTag, Mistake

class TagService:
    def __init__(self, db: Session):
        self.db = db

    def _tag_to_dict(self, tag: Tag) -> Dict[str, Any]:
        """将标签转为字典（含层级信息）"""
        return {
            "id": tag.id,
            "name": tag.name,
            "type": tag.type,
            "parent_id": tag.parent_id,
            "parent_name": tag.parent.name if tag.parent else None,
            "has_children": len(tag.children) > 0 if tag.children else False,
            "is_system": tag.user_id is None
        }

    def create_tag(self, name: str, type: str = "custom", parent_id: int = None, user_id: int = None) -> Tag:
        """创建标签（支持指定父标签）"""
        # 检查用户自己的标签或系统标签中是否已有同名标签
        existing_tag = self.db.query(Tag).filter(
            Tag.name == name,
            (Tag.user_id == user_id) | (Tag.user_id == None)
        ).first()
        if existing_tag:
            return existing_tag

        # 验证父标签存在
        if parent_id:
            parent = self.db.query(Tag).filter(Tag.id == parent_id).first()
            if not parent:
                raise ValueError("父标签不存在")

        new_tag = Tag(name=name, type=type, parent_id=parent_id, user_id=user_id)
        self.db.add(new_tag)
        try:
            self.db.commit()
            self.db.refresh(new_tag)
        except Exception:
            self.db.rollback()
            raise
        return new_tag

    def get_tag_by_id(self, tag_id: int) -> Optional[Tag]:
        """根据ID获取标签"""
        return self.db.query(Tag).filter(Tag.id == tag_id).first()

    def get_tag_by_name(self, name: str) -> Optional[Tag]:
        """根据名称获取标签"""
        return self.db.query(Tag).filter(Tag.name == name).first()

    def get_tags(self, type: str = None, page: int = 1, page_size: int = 100, user_id: int = None) -> List[Tag]:
        """获取标签列表（系统标签 + 用户自己的标签）"""
        query = self.db.query(Tag)

        if user_id is not None:
            query = query.filter((Tag.user_id == user_id) | (Tag.user_id == None))

        if type:
            query = query.filter(Tag.type == type)

        # MySQL 不支持 NULLS FIRST，用 CASE 等效：parent_id IS NULL 排前面
        query = query.order_by(
            case((Tag.parent_id.is_(None), 0), else_=1),
            Tag.parent_id.asc(),
            Tag.created_at.desc(),
        )

        offset = (page - 1) * page_size
        return query.offset(offset).limit(page_size).all()

    def get_tags_by_user(self, user_id: int, type: str = None) -> List[Tag]:
        """获取用户使用的标签"""
        query = self.db.query(Tag).join(
            MistakeTag, Tag.id == MistakeTag.tag_id
        ).join(
            Mistake, MistakeTag.mistake_id == Mistake.id
        ).filter(
            Mistake.user_id == user_id,
            Mistake.is_deleted == False
        )

        if type:
            query = query.filter(Tag.type == type)

        query = query.group_by(Tag.id).order_by(
            func.count(MistakeTag.id).desc()
        )

        return query.all()

    def get_tag_tree(self, type: str = None, user_id: int = None) -> List[Dict[str, Any]]:
        """获取标签树（层级结构）"""
        query = self.db.query(Tag)
        if user_id is not None:
            query = query.filter((Tag.user_id == user_id) | (Tag.user_id == None))
        if type:
            query = query.filter(Tag.type == type)
        all_tags = query.all()

        # 构建 id -> tag 映射
        tag_map = {t.id: t for t in all_tags}
        tree = []

        for tag in all_tags:
            if tag.parent_id is None or tag.parent_id not in tag_map:
                # 顶级节点
                node = self._tag_to_dict(tag)
                node["children"] = []
                for child in all_tags:
                    if child.parent_id == tag.id:
                        node["children"].append(self._tag_to_dict(child))
                tree.append(node)

        return tree

    def get_parent_tags(self, type: str = None, user_id: int = None) -> List[Tag]:
        """获取所有可作为父标签的标签（当前顶级标签）"""
        query = self.db.query(Tag).filter(Tag.parent_id == None)
        if user_id is not None:
            query = query.filter((Tag.user_id == user_id) | (Tag.user_id == None))
        if type:
            query = query.filter(Tag.type == type)
        return query.order_by(Tag.name).all()

    def update_tag(self, tag_id: int, name: str = None, type: str = None, parent_id: object = 'UNSET', user_id: int = None) -> Tag:
        """更新标签（支持修改父标签）"""
        tag = self.get_tag_by_id(tag_id)
        if not tag:
            raise ValueError("标签不存在")

        # 系统标签不允许普通用户修改
        if tag.user_id is None and user_id is not None:
            raise ValueError("系统标签不允许修改")
        # 只能修改自己的标签
        if tag.user_id is not None and user_id is not None and tag.user_id != user_id:
            raise ValueError("无权修改此标签")

        if name:
            existing_tag = self.db.query(Tag).filter(
                Tag.name == name, Tag.id != tag_id,
                (Tag.user_id == user_id) | (Tag.user_id == None)
            ).first()
            if existing_tag:
                raise ValueError("标签名称已存在")
            tag.name = name

        if type:
            tag.type = type

        if parent_id != 'UNSET':
            # 防止自环
            if parent_id == tag_id:
                raise ValueError("标签不能作为自身的父标签")
            if parent_id is not None:
                parent = self.db.query(Tag).filter(Tag.id == parent_id).first()
                if not parent:
                    raise ValueError("父标签不存在")
            tag.parent_id = parent_id

        try:
            self.db.commit()
            self.db.refresh(tag)
        except Exception:
            self.db.rollback()
            raise
        return tag

    def delete_tag(self, tag_id: int, user_id: int = None) -> bool:
        """删除标签（子标签提升为顶级）"""
        tag = self.get_tag_by_id(tag_id)
        if not tag:
            raise ValueError("标签不存在")

        # 系统标签不允许普通用户删除
        if tag.user_id is None and user_id is not None:
            raise ValueError("系统标签不允许删除")
        # 只能删除自己的标签
        if tag.user_id is not None and user_id is not None and tag.user_id != user_id:
            raise ValueError("无权删除此标签")

        # 将子标签提升为顶级
        self.db.query(Tag).filter(Tag.parent_id == tag_id).update({"parent_id": None})

        # 删除标签关联
        self.db.query(MistakeTag).filter(
            MistakeTag.tag_id == tag_id
        ).delete()

        self.db.delete(tag)
        try:
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        return True

    def import_tags(self, tags: List[Dict[str, str]], user_id: int = None) -> List[Tag]:
        """导入标签（支持 parent_id）"""
        created_tags = []
        for tag_data in tags:
            name = tag_data.get("name")
            type = tag_data.get("type", "custom")
            parent_id = tag_data.get("parent_id")

            if name:
                tag = self.create_tag(name, type, parent_id, user_id=user_id)
                created_tags.append(tag)

        return created_tags

    def get_tag_statistics(self, user_id: int) -> Dict[str, Any]:
        """获取标签统计信息"""
        type_stats = self.db.query(
            Tag.type,
            func.count(Tag.id).label("count")
        ).join(
            MistakeTag, Tag.id == MistakeTag.tag_id
        ).join(
            Mistake, MistakeTag.mistake_id == Mistake.id
        ).filter(
            Mistake.user_id == user_id,
            Mistake.is_deleted == False
        ).group_by(
            Tag.type
        ).all()

        top_tags = self.db.query(
            Tag.id,
            Tag.name,
            Tag.type,
            func.count(MistakeTag.id).label("usage_count")
        ).join(
            MistakeTag, Tag.id == MistakeTag.tag_id
        ).join(
            Mistake, MistakeTag.mistake_id == Mistake.id
        ).filter(
            Mistake.user_id == user_id,
            Mistake.is_deleted == False
        ).group_by(
            Tag.id
        ).order_by(
            func.count(MistakeTag.id).desc()
        ).limit(10).all()

        return {
            "type_statistics": [{
                "type": stat.type,
                "count": stat.count
            } for stat in type_stats],
            "top_tags": [{
                "id": tag.id,
                "name": tag.name,
                "type": tag.type,
                "usage_count": tag.usage_count
            } for tag in top_tags]
        }
