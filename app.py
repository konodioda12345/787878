import json
import re
import requests
import sqlite3
import hashlib
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from flask_socketio import SocketIO, emit, join_room, leave_room

app = Flask(__name__)
app.config['SECRET_KEY'] = 'secret_key'
socketio = SocketIO(app)

# 数据库连接函数
def get_db_connection():
    conn = sqlite3.connect('chat.db')
    conn.row_factory = sqlite3.Row
    return conn

# 数据库初始化
with app.app_context():
    conn = get_db_connection()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            nickname TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.execute('''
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
    conn.close()

# 在线用户存储
online_users = {}

@app.route('/')
def login():
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        nickname = request.form.get('nickname')
        
        if not username or not password or not nickname:
            return render_template('register.html', error='所有字段都是必填项')
        
        # 检查用户名是否已存在
        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        
        if user:
            conn.close()
            return render_template('register.html', error='用户名已存在')
        
        # 计算密码哈希
        password_hash = hashlib.sha256(password.encode('utf-8')).hexdigest()
        
        # 插入新用户
        conn.execute('''
            INSERT INTO users (username, password_hash, nickname) VALUES (?, ?, ?)
        ''', (username, password_hash, nickname))
        conn.commit()
        conn.close()
        
        # 注册成功后自动登录
        session['nickname'] = nickname
        return redirect(url_for('chat'))
    
    return render_template('register.html')

@app.route('/login', methods=['POST'])
def do_login():
    username = request.form.get('username')
    password = request.form.get('password')
    nickname = request.form.get('nickname')
    
    if not username or not password:
        return render_template('login.html', error='用户名和密码都是必填项')
    
    # 连接数据库
    conn = get_db_connection()
    
    # 查询用户
    user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
    conn.close()
    
    # 验证密码
    if user and hashlib.sha256(password.encode('utf-8')).hexdigest() == user['password_hash']:
        # 如果用户提供了昵称，则使用提供的昵称，否则使用数据库中的昵称
        session['nickname'] = nickname if nickname else user['nickname']
        session['username'] = username
        return redirect(url_for('chat'))
    else:
        return render_template('login.html', error='用户名或密码错误')

@app.route('/chat')
def chat():
    if 'nickname' not in session:
        return redirect(url_for('login'))
    return render_template('chat.html')

@app.route('/logout')
def logout():
    session.pop('nickname', None)
    session.pop('username', None)
    return redirect(url_for('login'))

@app.route('/api/history')
def get_history():
    if 'nickname' not in session:
        return jsonify({'status': 'error', 'message': '请先登录'})
    
    # 获取分页参数
    page = request.args.get('page', 1, type=int)
    limit = request.args.get('limit', 10, type=int)
    offset = (page - 1) * limit
    
    conn = get_db_connection()
    
    # 获取分页数据
    messages = conn.execute('''
        SELECT nickname, content, created_at FROM messages
        ORDER BY created_at DESC
        LIMIT ? OFFSET ?
    ''', (limit, offset)).fetchall()
    
    # 获取总记录数
    total_count = conn.execute('SELECT COUNT(*) FROM messages').fetchone()[0]
    
    conn.close()
    
    # 转换数据格式并反转顺序（因为我们按 DESC 查询，但需要返回 ASC 顺序）
    history = []
    for msg in reversed(messages):
        history.append({
            'nickname': msg['nickname'],
            'message': msg['content'],
            'time': msg['created_at']
        })
    
    return jsonify({
        'status': 'success',
        'history': history,
        'total': total_count,
        'page': page,
        'limit': limit
    })

@socketio.on('connect')
def handle_connect():
    if 'nickname' not in session:
        return
    
    nickname = session['nickname']
    online_users[nickname] = request.sid
    
    # 广播用户加入
    emit('user_joined', {
        'nickname': nickname,
        'online_users': list(online_users.keys())
    }, room='chat_room')
    
    # 加入聊天室
    join_room('chat_room')
    
    # 发送欢迎消息
    emit('receive_message', {
        'nickname': '系统',
        'message': f'欢迎 {nickname} 加入聊天室！'
    }, room='chat_room')

@socketio.on('disconnect')
def handle_disconnect():
    if 'nickname' not in session:
        return
    
    nickname = session['nickname']
    if nickname in online_users:
        del online_users[nickname]
    
    # 广播用户离开
    emit('user_left', {
        'nickname': nickname,
        'online_users': list(online_users.keys())
    }, room='chat_room')

@socketio.on('send_message')
def handle_message(data):
    if 'nickname' not in session or 'username' not in session:
        return
    
    nickname = session['nickname']
    username = session['username']
    message = data.get('message', '')
    
    # 获取用户ID
    conn = get_db_connection()
    user = conn.execute('SELECT id FROM users WHERE username = ?', (username,)).fetchone()
    
    # 确保用户存在
    if not user:
        conn.close()
        return
        
    user_id = user['id']
    
    # 存储聊天记录
    conn.execute('''
        INSERT INTO messages (user_id, username, nickname, content, message_type)
        VALUES (?, ?, ?, ?, ?)
    ''', (user_id, username, nickname, message, 'text'))
    conn.commit()
    conn.close()
    
    # 广播用户消息到聊天室
    emit('receive_message', {
        'nickname': nickname,
        'message': message
    }, room='chat_room')
    
    # 检测@电影功能
    if '@电影' in message:
        # 提取URL（支持@电影[url]格式）
        url_pattern = r'@电影\s*\[(https?://[^\]]+)\]'
        match = re.search(url_pattern, message)
        if match:
            video_url = match.group(1)
            # 构建解析服务器URL
            jx_url = f'https://jx.m3u8.tv/jiexi/?url={video_url}'
            # 生成iframe HTML
            iframe_html = f'<iframe src="{jx_url}" width="400" height="400" frameborder="0" allowfullscreen></iframe>'
            # 发送包含iframe的消息
            emit('receive_message', {
                'nickname': '电影助手',
                'message': iframe_html
            }, room='chat_room')
    
    # 检测@音乐一下功能
    if '@音乐一下' in message:
        try:
            # 调用API获取随机音乐
            url = "https://v2.xxapi.cn/api/randomkuwo"
            headers = {
                'User-Agent': 'xiaoxiaoapi/1.0.0'
            }
            response = requests.get(url, headers=headers)
            response.raise_for_status()  # 检查请求是否成功
            
            # 解析返回的JSON数据
            data = response.json()
            
            if data.get('code') == 200:
                # 提取音乐信息
                music_data = data.get('data', {})
                name = music_data.get('name', '未知歌曲')
                music_url = music_data.get('url', '')
                singer = music_data.get('singer', '未知歌手')
                image_url = music_data.get('image', '')
                
                # 生成音乐卡片HTML
                music_card = f'''
<div style="display: flex; align-items: center; padding: 10px; border-radius: 10px; background-color: #f5f5f5; margin: 10px 0;">
    <div style="margin-right: 15px;">
        <img src="{image_url}" alt="封面" width="100" height="100" style="border-radius: 8px; object-fit: cover;">
    </div>
    <div style="flex: 1;">
        <h3 style="margin: 0; color: #333;">{name}</h3>
        <p style="margin: 5px 0; color: #666;">{singer}</p>
        <audio controls style="width: 100%; margin-top: 10px;">
            <source src="{music_url}" type="audio/mpeg">
            您的浏览器不支持音频播放
        </audio>
    </div>
</div>
'''
                
                # 发送音乐卡片消息
                emit('receive_message', {
                    'nickname': '音乐助手',
                    'message': music_card
                }, room='chat_room')
            else:
                # 发送错误信息
                emit('receive_message', {
                    'nickname': '音乐助手',
                    'message': '获取音乐失败，请稍后再试'
                }, room='chat_room')
        except requests.exceptions.RequestException as e:
            print(f"获取音乐失败: {e}")
            # 发送错误信息到聊天室
            emit('receive_message', {
                'nickname': '音乐助手',
                'message': '音乐服务暂时不可用，请稍后再试'
            }, room='chat_room')
    
    # 检测@天气功能
    if '@天气' in message:
        try:
            # 使用模拟数据（API需要绑定手机号，暂用模拟数据）
            data = {
                'code': 200,
                'msg': '数据请求成功',
                'data': {
                    'city': '枣庄滕州',
                    'data': [
                        {
                            'date': '周六',
                            'temperature': '4-24℃',
                            'weather': '多云',
                            'wind': '北风4-5级',
                            'air_quality': '轻度'
                        },
                        {
                            'date': '周日',
                            'temperature': '2-11℃',
                            'weather': '晴',
                            'wind': '北风4-5级',
                            'air_quality': '良'
                        },
                        {
                            'date': '周一',
                            'temperature': '5-18℃',
                            'weather': '晴',
                            'wind': '西南风4-5级',
                            'air_quality': '良'
                        },
                        {
                            'date': '周二',
                            'temperature': '10-23℃',
                            'weather': '多云',
                            'wind': '南风3-4级',
                            'air_quality': '良'
                        },
                        {
                            'date': '周三',
                            'temperature': '5-17℃',
                            'weather': '多云',
                            'wind': '东北风3-4级',
                            'air_quality': '良'
                        },
                        {
                            'date': '周四',
                            'temperature': '5-12℃',
                            'weather': '小雨',
                            'wind': '东风3-4级',
                            'air_quality': '良'
                        }
                    ]
                },
                'update_time': '2024-05-25 14:30'
            }
            
            if data.get('code') == 200:
                # 提取天气信息
                weather_data = data.get('data', {})
                city_name = weather_data.get('city', '未知城市')
                forecast_list = weather_data.get('data', [])
                
                # 生成天气卡片HTML
                weather_card = f'''
<div style="padding: 20px; border-radius: 12px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); margin: 15px 0; box-shadow: 0 4px 15px rgba(0,0,0,0.1);">
    <h3 style="margin: 0 0 15px 0; color: white; text-align: center; font-size: 20px; font-weight: 600;">{city_name} 天气预报</h3>
    <div style="display: flex; flex-wrap: wrap; justify-content: space-between; gap: 10px;">
'''
                
                # 添加每天的天气信息
                for forecast in forecast_list:
                    date = forecast.get('date', '未知')
                    temperature = forecast.get('temperature', '未知')
                    weather = forecast.get('weather', '未知')
                    wind = forecast.get('wind', '未知')
                    air_quality = forecast.get('air_quality', '未知')
                    
                    # 根据天气设置不同的背景色
                    weather_color = '#ffffff'
                    if '晴' in weather:
                        weather_color = '#fff3cd'
                    elif '多云' in weather:
                        weather_color = '#d1ecf1'
                    elif '雨' in weather:
                        weather_color = '#cce7ff'
                    elif '雪' in weather:
                        weather_color = '#f8f9fa'
                    
                    weather_card += f'''
        <div style="width: calc(16.66% - 8px); padding: 12px; background-color: {weather_color}; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.05); text-align: center; transition: transform 0.2s;">
            <h4 style="margin: 0 0 8px 0; color: #333; font-size: 14px; font-weight: 600;">{date}</h4>
            <p style="margin: 5px 0; color: #666; font-size: 13px;">{weather}</p>
            <p style="margin: 5px 0; color: #ff6b35; font-weight: bold; font-size: 14px;">{temperature}</p>
            <p style="margin: 5px 0; color: #4a90e2; font-size: 11px; line-height: 1.3;">{wind}</p>
            <p style="margin: 5px 0; color: #5cb85c; font-size: 11px;">
                <span style="background-color: #e8f5e9; padding: 2px 6px; border-radius: 10px;">空气质量: {air_quality}</span>
            </p>
        </div>
'''
                
                weather_card += '''
    </div>
    <div style="margin-top: 12px; text-align: center; font-size: 12px; color: rgba(255,255,255,0.8);">
        更新时间: ''' + data.get('update_time', '') + '''
    </div>
</div>
'''
                
                # 发送天气卡片消息
                emit('receive_message', {
                    'nickname': '天气助手',
                    'message': weather_card
                }, room='chat_room')
            else:
                # 发送错误信息
                error_msg = data.get('msg', '获取天气信息失败')
                emit('receive_message', {
                    'nickname': '天气助手',
                    'message': f'获取天气信息失败: {error_msg}'
                }, room='chat_room')
        except requests.exceptions.RequestException as e:
            print(f"获取天气失败: {e}")
            # 发送错误信息到聊天室
            emit('receive_message', {
                'nickname': '天气助手',
                'message': '天气服务暂时不可用，请稍后再试'
            }, room='chat_room')
    
    # 检测@哈基米功能
    if '@哈基米' in message:
        # 提取用户的问题（去除@哈基米前缀）
        user_question = re.sub(r'@哈基米\s*', '', message).strip()
        if user_question:
            try:
                # 哈基米功能逻辑
                ai_response = ""
                
                # 检查打招呼
                greeting_patterns = ['你好', 'hello', 'hi', '您好', '嗨', '早上好', '晚上好', '中午好']
                for pattern in greeting_patterns:
                    if pattern in user_question:
                        ai_response = '曼波！'
                        break
                
                # 检查询问名字
                if not ai_response and re.search(r'(叫什么|名字|是谁)', user_question):
                    ai_response = '哈基米！'
                
                # 如果没有匹配的回复，默认回复
                if not ai_response:
                    ai_response = '抱歉，我还不太明白您的意思呢！'
                
                # 发送回复
                emit('receive_message', {
                    'nickname': '哈基米',
                    'message': ai_response
                }, room='chat_room')
            except Exception as e:
                print(f"哈基米功能出错: {e}")
    
    # 检测@小视频功能
    if '@小视频' in message:
        try:
            # 调用小视频API获取数据
            api_url = "https://v2.xxapi.cn/api/meinv"
            headers = {
                'User-Agent': 'xiaoxiaoapi/1.0.0'
            }
            response = requests.get(api_url, headers=headers)
            response.raise_for_status()  # 检查请求是否成功
            
            # 解析返回的JSON数据
            data = response.json()
            
            if data.get('code') == 200:
                # 获取视频URL
                video_url = data.get('data', '')
                if video_url:
                    # 生成视频播放器HTML
                    video_html = f'''<div style="margin: 15px 0; padding: 15px; border-radius: 12px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); box-shadow: 0 4px 15px rgba(0,0,0,0.1);">
    <h3 style="margin: 0 0 10px 0; color: white; font-size: 18px; font-weight: 600;">小视频推荐</h3>
    <div style="background-color: black; border-radius: 8px; overflow: hidden;">
        <video src="{video_url}" controls style="width: 100%; max-width: 480px; height: auto; display: block; margin: 0 auto;">
            您的浏览器不支持视频播放
        </video>
    </div>
</div>'''
                    # 发送包含视频的消息
                    emit('receive_message', {
                        'nickname': '小视频助手',
                        'message': video_html
                    }, room='chat_room')
                else:
                    # 发送错误信息
                    emit('receive_message', {
                        'nickname': '小视频助手',
                        'message': '获取视频失败，视频URL为空'
                    }, room='chat_room')
            else:
                # 发送错误信息
                error_msg = data.get('msg', '获取视频失败')
                emit('receive_message', {
                    'nickname': '小视频助手',
                    'message': f'获取视频失败: {error_msg}'
                }, room='chat_room')
        except requests.exceptions.RequestException as e:
            print(f"获取小视频失败: {e}")
            # 发送错误信息到聊天室
            emit('receive_message', {
                'nickname': '小视频助手',
                'message': '小视频服务暂时不可用，请稍后再试'
            }, room='chat_room')

if __name__ == '__main__':
    socketio.run(app, host='0.0.0.0', port=5005, debug=False)