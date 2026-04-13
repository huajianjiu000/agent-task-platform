#!/bin/bash
# Agent派单平台启动脚本

echo "🚀 Agent派单平台启动中..."
cd "$(dirname "$0")"
python app.py
