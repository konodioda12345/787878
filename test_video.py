import requests
import time
import json
import socketio

# 创建Socket.IO客户端
sio = socketio.Client()

# 登录测试
print("=== 登录测试 ===")
login_url = 'http://localhost:5006/login'
login_data = {
    'username': 'admin',
    'password': 'password123',
    'nickname': '测试用户'
}

# 保持会话
session = requests.Session()
login_response = session.post(login_url, data=login_data, allow_redirects=False)
print(f"登录响应状态码: {login_response.status_code}")

# 获取Cookie用于Socket.IO连接
cookies = session.cookies.get_dict()
cookie_string = '; '.join([f'{k}={v}' for k, v in cookies.items()])

# Socket.IO事件处理
@sio.event
def connect():
    print("=== Socket.IO连接成功 ===")
    # 发送@小视频消息测试
    sio.emit('send_message', {'message': '@小视频'})
    print("已发送@小视频请求")

@sio.event
def receive_message(data):
    print(f"\n收到消息:")
    print(f"发送者: {data['nickname']}")
    if '小视频助手' in data['nickname']:
        print("收到小视频回复，功能正常！")
        sio.disconnect()
    else:
        print(f"内容: {data['message'][:100]}...")  # 只显示前100个字符

@sio.event
def connect_error(data):
    print(f"连接错误: {data}")

@sio.event
def disconnect():
    print("=== Socket.IO连接断开 ===")

# 连接Socket.IO服务器
try:
    print("\n=== 连接Socket.IO服务器 ===")
    sio.connect('http://localhost:5006', headers={'Cookie': cookie_string})
    sio.wait(10)  # 等待10秒
    print("\n=== 测试完成 ===")
except Exception as e:
    print(f"Socket.IO测试失败: {e}")
    print("\n请手动在浏览器中测试@小视频功能")