#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
生成bcrypt密码哈希值的工具脚本
用于生成测试用户的密码哈希值
"""

from passlib.context import CryptContext

# 创建密码加密上下文（与后端保持一致）
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# 测试密码
password = "123456"

# 生成哈希值
hashed = pwd_context.hash(password)

print("=" * 60)
print("密码哈希生成工具")
print("=" * 60)
print(f"密码: {password}")
print(f"哈希值: {hashed}")
print("=" * 60)
print("\nSQL插入语句:")
print(f"INSERT INTO users (username, email, password_hash, nickname, grade) VALUES")
print(f"('test', 'test@example.com', '{hashed}', '测试用户', '高一'),")
print(f"('student', 'student@example.com', '{hashed}', '学生小明', '高二'),")
print(f"('admin', 'admin@example.com', '{hashed}', '管理员', '高三');")
print("=" * 60)
