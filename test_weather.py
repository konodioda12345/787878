import requests
import time

# 登录测试
print("=== 登录测试 ===")
login_url = 'http://localhost:5006/login'
login_data = {
    'username': 'admin',
    'password': 'password123',
    'nickname': '测试用户'
}

login_response = requests.post(login_url, data=login_data, allow_redirects=False)
print(f"登录响应状态码: {login_response.status_code}")
print(f"重定向位置: {login_response.headers.get('Location')}")

# 获取会话
session = requests.Session()
session.post(login_url, data=login_data, allow_redirects=False)

# 获取历史记录测试
print("\n=== 获取历史记录测试 ===")
history_url = 'http://localhost:5006/api/history'
history_response = session.get(history_url)
print(f"历史记录响应状态码: {history_response.status_code}")
print(f"历史记录内容: {history_response.json()}")

print("\n=== 测试完成 ===")
print("请在浏览器中访问 http://localhost:5006 并发送 '@天气' 来测试天气功能")