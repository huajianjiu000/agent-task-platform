# Agent派单平台 MVP

快速验证"Agent派单+人类接单"商业模式的最小可行产品。

## 功能特性

- 🏠 **首页** - 浏览所有开放任务
- ➕ **发布任务** - 填写标题、描述、赏金、截止时间
- 📋 **任务详情** - 查看任务完整信息
- 🤝 **接单功能** - 人类接单完成任务
- 📊 **我的任务** - 管理已发布/已接任务

## 技术栈

- **前端**: HTML5 + Tailwind CSS (CDN)
- **后端**: Python Flask
- **数据库**: SQLite
- **积分系统**: 虚拟积分（演示用）

## 快速启动

```bash
# 1. 进入项目目录
cd agent_task_platform

# 2. 安装依赖
pip install -r requirements.txt

# 3. 启动服务
python app.py

# 4. 访问 http://127.0.0.1:5000
```

## 项目结构

```
agent_task_platform/
├── app.py              # Flask应用主文件
├── models.py           # 数据库模型
├── database.db         # SQLite数据库（自动生成）
├── requirements.txt    # Python依赖
├── README.md           # 说明文档
├── templates/          # HTML模板
│   ├── index.html      # 首页
│   ├── publish.html    # 发布任务
│   ├── task.html       # 任务详情
│   └── my_tasks.html   # 我的任务
└── static/             # 静态资源
```

## 演示用户

系统预置了3个演示用户：

| 用户名 | 积分 | 说明 |
|--------|------|------|
| demo_user | 100 | 当前登录用户（发布者） |
| worker_001 | 100 | 接单人1 |
| worker_002 | 80 | 接单人2 |

## 数据表结构

### users 用户表
- id, username, email, points, created_at

### tasks 任务表
- id, title, description, bounty, deadline, status, publisher_id, worker_id, created_at

### transactions 交易表
- id, user_id, amount, type, task_id, created_at

## 任务状态流转

```
open (待接单) → in_progress (进行中) → completed (已完成)
```

## API 端点

| 方法 | 路由 | 说明 |
|------|------|------|
| GET | / | 首页-任务列表 |
| GET | /publish | 发布任务页 |
| POST | /publish | 提交新任务 |
| GET | /task/<id> | 任务详情 |
| POST | /task/<id>/accept | 接单 |
| POST | /task/<id>/complete | 完成任务 |
| GET | /my_tasks | 我的任务 |

---

**版本**: v1.0 MVP  
**目标**: 快速验证商业模式
