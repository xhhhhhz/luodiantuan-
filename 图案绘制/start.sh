#!/bin/bash
echo "AI图像匹配绘图系统 - 启动脚本"
echo "================================"

echo "检查Python环境..."
python3 --version
if [ $? -ne 0 ]; then
    echo "错误: 未找到Python，请先安装Python 3.7+"
    exit 1
fi

echo ""
echo "检查依赖包..."
pip3 show flask > /dev/null 2>&1
if [ $? -ne 0 ]; then
    echo "安装依赖包..."
    pip3 install -r requirements.txt
    if [ $? -ne 0 ]; then
        echo "错误: 依赖包安装失败"
        exit 1
    fi
fi

echo ""
echo "检查参考图像目录..."
if [ ! -d "reference_images" ]; then
    echo "创建参考图像目录..."
    mkdir reference_images
fi

echo ""
echo "启动服务器..."
echo "服务器将在 http://localhost:5000 启动"
echo "按 Ctrl+C 停止服务器"
echo ""
python3 app.py
