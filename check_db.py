import sqlite3

# 检查数据库结构
def check_database_structure():
    print("检查数据库结构...")
    try:
        conn = sqlite3.connect('chat.db')
        cursor = conn.cursor()
        
        # 检查所有表
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()
        print("数据库中的表:")
        for table in tables:
            print(f"  - {table[0]}")
        
        # 检查users表结构
        print("\n用户表(users)结构:")
        cursor.execute("PRAGMA table_info(users)")
        users_columns = cursor.fetchall()
        for col in users_columns:
            print(f"  {col[1]}: {col[2]}")
        
        # 检查messages表结构
        print("\n聊天记录表(messages)结构:")
        cursor.execute("PRAGMA table_info(messages)")
        messages_columns = cursor.fetchall()
        for col in messages_columns:
            print(f"  {col[1]}: {col[2]}")
        
        # 检查外键
        print("\n外键约束:")
        cursor.execute("PRAGMA foreign_key_list(messages)")
        foreign_keys = cursor.fetchall()
        for fk in foreign_keys:
            print(f"  messages.{fk[3]} -> {fk[2]}.{fk[4]}")
        
        conn.close()
        print("\n数据库结构检查完成")
        return True
    except Exception as e:
        print(f"数据库结构检查失败: {e}")
        return False

# 检查数据库内容
def check_database_content():
    print("\n检查数据库内容...")
    try:
        conn = sqlite3.connect('chat.db')
        cursor = conn.cursor()
        
        # 检查用户表
        cursor.execute("SELECT COUNT(*) FROM users")
        user_count = cursor.fetchone()[0]
        print(f"用户表记录数: {user_count}")
        
        if user_count > 0:
            cursor.execute("SELECT id, username, nickname FROM users")
            users = cursor.fetchall()
            print("用户列表:")
            for user in users:
                print(f"  ID: {user[0]}, 用户名: {user[1]}, 昵称: {user[2]}")
        
        # 检查聊天记录表
        cursor.execute("SELECT COUNT(*) FROM messages")
        message_count = cursor.fetchone()[0]
        print(f"聊天记录表记录数: {message_count}")
        
        if message_count > 0:
            cursor.execute("SELECT id, nickname, content, created_at FROM messages ORDER BY created_at DESC LIMIT 5")
            messages = cursor.fetchall()
            print("最近5条聊天记录:")
            for msg in messages:
                print(f"  {msg[3]} - {msg[1]}: {msg[2]}")
        
        conn.close()
        print("\n数据库内容检查完成")
        return True
    except Exception as e:
        print(f"数据库内容检查失败: {e}")
        return False

# 测试插入一条测试消息
def test_insert_message():
    print("\n测试插入一条测试消息...")
    try:
        conn = sqlite3.connect('chat.db')
        cursor = conn.cursor()
        
        # 获取一个用户ID
        cursor.execute("SELECT id, username, nickname FROM users LIMIT 1")
        user = cursor.fetchone()
        
        if user:
            user_id, username, nickname = user
            print(f"使用用户: {nickname} (ID: {user_id})")
            
            # 插入测试消息
            cursor.execute('''
                INSERT INTO messages (user_id, username, nickname, content, message_type)
                VALUES (?, ?, ?, ?, ?)
            ''', (user_id, username, nickname, '这是一条测试消息', 'text'))
            conn.commit()
            print("测试消息插入成功")
            
            # 验证插入
            cursor.execute("SELECT COUNT(*) FROM messages")
            message_count = cursor.fetchone()[0]
            print(f"插入后聊天记录表记录数: {message_count}")
        else:
            print("没有找到用户，无法插入测试消息")
        
        conn.close()
        return True
    except Exception as e:
        print(f"测试消息插入失败: {e}")
        return False

if __name__ == "__main__":
    print("=== 数据库检查工具 ===")
    check_database_structure()
    check_database_content()
    test_insert_message()
    print("\n=== 检查完成 ===")