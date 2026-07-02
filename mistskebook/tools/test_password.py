from passlib.context import CryptContext

# 密码加密上下文
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# 测试密码和哈希
password = "123456"
db_hash = "$2b$12$gFgu30ZIOGaQVnTTaDh/iufTnJID3PkmcyhYsZmLc4Fss/w/qd4ka"

print('测试密码验证...')
print(f'密码: {password}')
print(f'数据库哈希: {db_hash}')

# 验证密码
result = pwd_context.verify(password, db_hash)
print(f'验证结果: {result}')

# 生成新的哈希值进行比较
new_hash = pwd_context.hash(password)
print(f'新生成的哈希: {new_hash}')
print(f'两个哈希是否相同: {db_hash == new_hash}')
