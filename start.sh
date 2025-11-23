#!/bin/bash

echo "========================================="
echo "📖 在线小说听书助手 启动脚本"
echo "========================================="

# 检查 Python 环境
if ! command -v python3 &> /dev/null; then
    echo "❌ 未找到 Python3，请先安装 Python"
    exit 1
fi

# 检查依赖
echo "📦 检查依赖..."
pip3 install -r requirements.txt -q

# 检查 Ollama 服务
echo "🔍 检查 Ollama 服务..."
if ! curl -s http://localhost:11434/api/tags > /dev/null; then
    echo "⚠️  警告: Ollama 服务未运行，请先启动 Ollama"
    echo "   运行命令: ollama serve"
    read -p "是否继续启动 Web 服务? (y/n): " continue
    if [ "$continue" != "y" ]; then
        exit 1
    fi
fi

# 启动服务
echo "🚀 启动 Web 服务..."
echo "========================================="
python3 api_server.py
