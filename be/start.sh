#!/bin/bash
# 后端开发服务器启动脚本

echo "Starting backend development server..."
echo "API: http://localhost:8000"
echo "Docs: http://localhost:8000/docs"
echo ""

uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
