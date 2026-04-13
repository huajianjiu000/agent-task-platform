from flask import Flask, render_template, request, jsonify, redirect, url_for, session
import sqlite3
from models import get_db, init_db
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'agent_platform_secret_key_2024'

# 初始化数据库
init_db()

# 当前用户（简化版，演示用）
CURRENT_USER_ID = 1
CURRENT_USERNAME = 'demo_user'

def get_current_user():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM users WHERE id = ?', (CURRENT_USER_ID,))
    user = cursor.fetchone()
    conn.close()
    return dict(user) if user else None

@app.route('/')
def index():
    """首页 - 任务列表"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT t.*, u.username as publisher_name
        FROM tasks t
        LEFT JOIN users u ON t.publisher_id = u.id
        WHERE t.status = 'open'
        ORDER BY t.created_at DESC
    ''')
    tasks = [dict(row) for row in cursor.fetchall()]
    
    user = get_current_user()
    conn.close()
    return render_template('index.html', tasks=tasks, user=user)

@app.route('/publish', methods=['GET', 'POST'])
def publish():
    """发布任务"""
    if request.method == 'POST':
        title = request.form.get('title')
        description = request.form.get('description')
        bounty = int(request.form.get('bounty'))
        deadline = request.form.get('deadline')
        
        user = get_current_user()
        if user['points'] < bounty:
            return jsonify({'error': '积分不足'}), 400
        
        conn = get_db()
        cursor = conn.cursor()
        
        # 扣除积分
        cursor.execute('UPDATE users SET points = points - ? WHERE id = ?', (bounty, CURRENT_USER_ID))
        
        # 创建任务
        cursor.execute('''
            INSERT INTO tasks (title, description, bounty, deadline, publisher_id)
            VALUES (?, ?, ?, ?, ?)
        ''', (title, description, bounty, deadline, CURRENT_USER_ID))
        
        # 记录交易
        cursor.execute('''
            INSERT INTO transactions (user_id, amount, type, task_id)
            VALUES (?, ?, 'publish', ?)
        ''', (CURRENT_USER_ID, -bounty, cursor.lastrowid))
        
        conn.commit()
        conn.close()
        
        return redirect(url_for('index'))
    
    user = get_current_user()
    return render_template('publish.html', user=user)

@app.route('/task/<int:task_id>')
def task_detail(task_id):
    """任务详情"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT t.*, 
               p.username as publisher_name,
               w.username as worker_name
        FROM tasks t
        LEFT JOIN users p ON t.publisher_id = p.id
        LEFT JOIN users w ON t.worker_id = w.id
        WHERE t.id = ?
    ''', (task_id,))
    task = dict(cursor.fetchone())
    conn.close()
    
    user = get_current_user()
    return render_template('task.html', task=task, user=user)

@app.route('/task/<int:task_id>/accept', methods=['POST'])
def accept_task(task_id):
    """接单"""
    conn = get_db()
    cursor = conn.cursor()
    
    # 检查任务状态
    cursor.execute('SELECT * FROM tasks WHERE id = ? AND status = ?', (task_id, 'open'))
    task = cursor.fetchone()
    
    if not task:
        return jsonify({'error': '任务不存在或已被人接单'}), 400
    
    # 更新任务状态
    cursor.execute('''
        UPDATE tasks 
        SET status = 'in_progress', worker_id = ?
        WHERE id = ?
    ''', (CURRENT_USER_ID, task_id))
    
    conn.commit()
    conn.close()
    
    return jsonify({'success': True, 'message': '接单成功！'})

@app.route('/task/<int:task_id>/complete', methods=['POST'])
def complete_task(task_id):
    """完成任务"""
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM tasks WHERE id = ? AND worker_id = ?', (task_id, CURRENT_USER_ID))
    task = cursor.fetchone()
    
    if not task:
        return jsonify({'error': '任务不存在或你不是接单人'}), 400
    
    # 更新任务状态
    cursor.execute("UPDATE tasks SET status = 'completed' WHERE id = ?", (task_id,))
    
    # 给接单人增加积分
    cursor.execute('UPDATE users SET points = points + ? WHERE id = ?', (task['bounty'], CURRENT_USER_ID))
    
    # 记录交易
    cursor.execute('''
        INSERT INTO transactions (user_id, amount, type, task_id)
        VALUES (?, ?, 'earn', ?)
    ''', (CURRENT_USER_ID, task['bounty'], task_id))
    
    conn.commit()
    conn.close()
    
    return jsonify({'success': True, 'message': '任务完成，积分已到账！'})

@app.route('/my_tasks')
def my_tasks():
    """我的任务"""
    user = get_current_user()
    conn = get_db()
    cursor = conn.cursor()
    
    # 已发布任务
    cursor.execute('''
        SELECT t.*, w.username as worker_name
        FROM tasks t
        LEFT JOIN users w ON t.worker_id = w.id
        WHERE t.publisher_id = ?
        ORDER BY t.created_at DESC
    ''', (CURRENT_USER_ID,))
    published = [dict(row) for row in cursor.fetchall()]
    
    # 已接任务
    cursor.execute('''
        SELECT t.*, p.username as publisher_name
        FROM tasks t
        LEFT JOIN users p ON t.publisher_id = p.id
        WHERE t.worker_id = ?
        ORDER BY t.created_at DESC
    ''', (CURRENT_USER_ID,))
    accepted = [dict(row) for row in cursor.fetchall()]
    
    conn.close()
    return render_template('my_tasks.html', user=user, published=published, accepted=accepted)

@app.route('/api/user')
def api_user():
    """获取当前用户信息"""
    return jsonify(get_current_user())

if __name__ == '__main__':
    print("🚀 Agent派单平台启动中...")
    print("📍 访问地址: http://127.0.0.1:5000")
    app.run(debug=True, port=5000)
