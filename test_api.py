import requests
import json

# 使用会话保持登录状态
session = requests.Session()

# 先登录
def login():
    print("尝试登录...")
    login_data = {
        'username': 'admin',
        'password': '123456',
        'nickname': '管理员'
    }
    try:
        response = session.post('http://localhost:5005/login', data=login_data)
        print(f"登录响应状态码: {response.status_code}")
        print(f"登录后重定向到: {response.url}")
        return True
    except Exception as e:
        print(f"登录失败: {e}")
        return False

# 测试获取历史记录
def test_get_history():
    print("\n测试获取历史记录API...")
    try:
        response = session.get('http://localhost:5005/api/history')
        print(f"API响应状态码: {response.status_code}")
        print(f"API响应内容: {response.text}")
        data = response.json()
        print(f"API响应状态: {data['status']}")
        if data['status'] == 'success':
            print(f"获取到的历史记录数量: {len(data['history'])}")
            if len(data['history']) > 0:
                print("历史记录:")
                for msg in data['history']:
                    print(f"{msg['time']} - {msg['nickname']}: {msg['message']}")
        else:
            print(f"错误信息: {data['message']}")
    except Exception as e:
        print(f"API测试失败: {e}")
        import traceback
        traceback.print_exc()

# 测试发送消息
def test_send_message():
    print("\n测试发送消息...")
    try:
        # 注意：这里我们直接测试Socket.IO功能比较复杂
        # 我们可以模拟一个简单的HTTP请求，但实际的Socket.IO消息需要特殊处理
        print("Socket.IO消息发送测试需要特殊客户端，这里跳过")
        print("建议手动在浏览器中测试聊天功能")
    except Exception as e:
        print(f"发送消息测试失败: {e}")

if __name__ == "__main__":
    if login():
        test_get_history()
        test_send_message()
    else:
        print("登录失败，无法继续测试")