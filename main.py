from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
import sqlite3
from models import get_db, init_db
from pathlib import Path

app = FastAPI(title="Agent派单平台")

# 配置Jinja2模板
BASE_DIR = Path(__file__).parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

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


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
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
    return templates.TemplateResponse("index.html", {"request": request, "tasks": tasks, "user": user})


@app.route("/publish", methods=["GET", "POST"])
async def publish(request: Request):
    """发布任务"""
    if request.method == "POST":
        # FastAPI获取表单数据
        form_data = await request.form()
        title = form_data.get("title")
        description = form_data.get("description")
        bounty = int(form_data.get("bounty"))
        deadline = form_data.get("deadline") or None
        
        user = get_current_user()
        if user['points'] < bounty:
            return JSONResponse({'error': '积分不足'}, status_code=400)
        
        conn = get_db()
        cursor = conn.cursor()
        
        # 扣除积分
        cursor.execute('UPDATE users SET points = points - ? WHERE id = ?', (bounty, CURRENT_USER_ID))
        
        # 创建任务
        cursor.execute('''
            INSERT INTO tasks (title, description, bounty, deadline, publisher_id)
            VALUES (?, ?, ?, ?, ?)
        ''', (title, description, bounty, deadline, CURRENT_USER_ID))
        
        task_id = cursor.lastrowid
        
        # 记录交易
        cursor.execute('''
            INSERT INTO transactions (user_id, amount, type, task_id)
            VALUES (?, ?, 'publish', ?)
        ''', (CURRENT_USER_ID, -bounty, task_id))
        
        conn.commit()
        conn.close()
        
        return RedirectResponse(url="/", status_code=303)
    
    user = get_current_user()
    return templates.TemplateResponse("publish.html", {"request": request, "user": user})


@app.get("/task/{task_id}", response_class=HTMLResponse)
async def task_detail(request: Request, task_id: int):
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
    return templates.TemplateResponse("task.html", {"request": request, "task": task, "user": user})


@app.post("/task/{task_id}/accept")
async def accept_task(task_id: int):
    """接单"""
    conn = get_db()
    cursor = conn.cursor()
    
    # 检查任务状态
    cursor.execute('SELECT * FROM tasks WHERE id = ? AND status = ?', (task_id, 'open'))
    task = cursor.fetchone()
    
    if not task:
        return JSONResponse({'error': '任务不存在或已被人接单'}, status_code=400)
    
    # 更新任务状态
    cursor.execute('''
        UPDATE tasks 
        SET status = 'in_progress', worker_id = ?
        WHERE id = ?
    ''', (CURRENT_USER_ID, task_id))
    
    conn.commit()
    conn.close()
    
    return {"success": True, "message": "接单成功！"}


@app.post("/task/{task_id}/complete")
async def complete_task(task_id: int):
    """完成任务"""
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM tasks WHERE id = ? AND worker_id = ?', (task_id, CURRENT_USER_ID))
    task = cursor.fetchone()
    
    if not task:
        return JSONResponse({'error': '任务不存在或你不是接单人'}, status_code=400)
    
    task = dict(task)
    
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
    
    return {"success": True, "message": "任务完成，积分已到账！"}


@app.get("/my_tasks", response_class=HTMLResponse)
async def my_tasks(request: Request):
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
    return templates.TemplateResponse("my_tasks.html", {
        "request": request, 
        "user": user, 
        "published": published, 
        "accepted": accepted
    })


@app.get("/api/user")
async def api_user():
    """获取当前用户信息"""
    return get_current_user()


if __name__ == "__main__":
    import uvicorn
    print("🚀 Agent派单平台启动中...")
    print("📍 访问地址: http://127.0.0.1:5000")
    uvicorn.run(app, host="0.0.0.0", port=5000)
