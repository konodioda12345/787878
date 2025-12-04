import sqlite3
import hashlib

# 创建数据库连接
conn = sqlite3.connect('chat.db')
cursor = conn.cursor()

# 创建用户表
cursor.execute('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        nickname TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
''')

# 创建聊天记录表
cursor.execute('''
    CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        username TEXT NOT NULL,
        nickname TEXT NOT NULL,
        content TEXT NOT NULL,
        message_type TEXT DEFAULT 'text',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users (id)
    )
''')

# 创建一个默认用户（用户名：admin，密码：123456）
default_username = 'admin'
default_password = '123456'
default_nickname = '管理员'

# 计算密码哈希
password_hash = hashlib.sha256(default_password.encode('utf-8')).hexdigest()

# 插入默认用户
cursor.execute('''
    INSERT OR IGNORE INTO users (username, password_hash, nickname) VALUES (?, ?, ?)
''', (default_username, password_hash, default_nickname))

# 提交更改并关闭连接
conn.commit()
conn.close()

print("数据库创建成功！")
print(f"默认用户：{default_username}")
print(f"默认密码：{default_password}")