import requests
import json
import sqlite3

# 测试API获取历史记录
def test_get_history():
    print("测试获取历史记录API...")
    try:
        response = requests.get('http://localhost:5001/api/history')
        data = response.json()
        print(f"API响应状态: {data['status']}")
        if data['status'] == 'success':
            print(f"获取到的历史记录数量: {len(data['history'])}")
            if len(data['history']) > 0:
                print("最近5条记录:")
                for msg in data['history'][-5:]:
                    print(f"{msg['time']} - {msg['nickname']}: {msg['message']}")
        else:
            print(f"错误信息: {data['message']}")
    except Exception as e:
        print(f"API测试失败: {e}")

# 直接检查数据库中的记录
def check_database_records():
    print("\n直接检查数据库记录...")
    try:
        conn = sqlite3.connect('chat.db')
        cursor = conn.cursor()
        
        # 检查用户表
        cursor.execute("SELECT COUNT(*) FROM users")
        user_count = cursor.fetchone()[0]
        print(f"用户表记录数: {user_count}")
        
        # 检查聊天记录表
        cursor.execute("SELECT COUNT(*) FROM messages")
        message_count = cursor.fetchone()[0]
        print(f"聊天记录表记录数: {message_count}")
        
        # 显示最近5条记录
        if message_count > 0:
            print("最近5条聊天记录:")
            cursor.execute("SELECT nickname, content, created_at FROM messages ORDER BY created_at DESC LIMIT 5")
            messages = cursor.fetchall()
            for msg in reversed(messages):
                print(f"{msg[2]} - {msg[0]}: {msg[1]}")
        
        conn.close()
    except Exception as e:
        print(f"数据库检查失败: {e}")

# 测试数据库连接和表结构
def test_database_structure():
    print("\n测试数据库结构...")
    try:
        conn = sqlite3.connect('chat.db')
        cursor = conn.cursor()
        
        # 检查用户表结构
        cursor.execute("PRAGMA table_info(users)")
        users_schema = cursor.fetchall()
        print("用户表结构:")
        for col in users_schema:
            print(f"  {col[1]}: {col[2]}")
        
        # 检查聊天记录表结构
        cursor.execute("PRAGMA table_info(messages)")
        messages_schema = cursor.fetchall()
        print("聊天记录表结构:")
        for col in messages_schema:
            print(f"  {col[1]}: {col[2]}")
        
        conn.close()
        print("数据库结构测试通过")
    except Exception as e:
        print(f"数据库结构测试失败: {e}")

if __name__ == "__main__":
    print("开始测试聊天记录功能...")
    test_database_structure()
    check_database_records()
    test_get_history()
    print("\n测试完成!")