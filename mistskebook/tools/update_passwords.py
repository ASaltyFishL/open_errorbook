from passlib.context import CryptContext
import mysql.connector

# 密码加密上下文
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# 生成新的密码哈希
password = "123456"
new_hash = pwd_context.hash(password)
print(f'新生成的密码哈希: {new_hash}')
print(f'密码验证结果: {pwd_context.verify(password, new_hash)}')

# 数据库连接配置
config = {
    'user': 'root',
    'password': '123456',
    'host': 'localhost',
    'database': 'mistake_book'
}

try:
    print('\n连接数据库...')
    cnx = mysql.connector.connect(**config)
    cursor = cnx.cursor()

    # 更新所有用户的密码哈希
    update_query = "UPDATE users SET password_hash = %s"
    cursor.execute(update_query, (new_hash,))
    cnx.commit()

    print(f'成功更新 {cursor.rowcount} 个用户的密码哈希值')

    # 验证更新结果
    cursor.execute("SELECT id, username, password_hash FROM users")
    for (id, username, password_hash) in cursor:
        print(f'用户: {username}, 哈希值: {password_hash}')
        verify_result = pwd_context.verify(password, password_hash)
        print(f'密码验证: {verify_result}')

    cursor.close()
    cnx.close()
    print('\n密码更新完成！')

except mysql.connector.Error as err:
    print(f"数据库错误: {err}")
