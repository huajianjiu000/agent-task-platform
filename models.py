import sqlite3
from datetime import datetime

DATABASE = 'database.db'

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()
    
    # 用户表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT,
            points INTEGER DEFAULT 100,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # 任务表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            bounty INTEGER NOT NULL,
            deadline TEXT,
            status TEXT DEFAULT 'open',
            publisher_id INTEGER,
            worker_id INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (publisher_id) REFERENCES users(id),
            FOREIGN KEY (worker_id) REFERENCES users(id)
        )
    ''')
    
    # 积分交易表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            amount INTEGER,
            type TEXT,
            task_id INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (task_id) REFERENCES tasks(id)
        )
    ''')
    
    # 初始化演示用户
    cursor.execute('SELECT COUNT(*) FROM users')
    if cursor.fetchone()[0] == 0:
        cursor.execute("INSERT INTO users (username, email, points) VALUES ('demo_user', 'demo@example.com', 100)")
        cursor.execute("INSERT INTO users (username, email, points) VALUES ('worker_001', 'worker@example.com', 100)")
        cursor.execute("INSERT INTO users (username, email, points) VALUES ('worker_002', 'worker@example.com', 80)")
        conn.commit()
    
    conn.close()

if __name__ == '__main__':
    init_db()
    print("数据库初始化完成！")
