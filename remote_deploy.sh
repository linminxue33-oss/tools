#!/bin/bash

set -e

echo "========================================"
echo "微信公众号文章抓取工具 - 自动部署脚本"
echo "========================================"
echo ""

PROJECT_DIR="/opt/wechat-article-tool"

echo "[1/8] 进入项目目录..."
cd $PROJECT_DIR
echo "当前目录: $PWD"
echo ""

echo "[2/8] 更新系统软件包..."
apt update -y
echo "系统更新完成"
echo ""

echo "[3/8] 安装Python环境和必要工具..."
apt install -y python3 python3-pip python3-venv unzip
echo "环境安装完成"
echo ""

echo "[4/8] 解压项目文件..."
if [ -f "wechat-article-tool.zip" ]; then
    unzip -o wechat-article-tool.zip
    rm -f wechat-article-tool.zip
    echo "项目文件解压完成"
else
    echo "警告: 未找到 wechat-article-tool.zip 文件"
    echo "请先上传压缩包到 $PROJECT_DIR 目录"
    exit 1
fi
echo ""

echo "[5/8] 创建Python虚拟环境..."
cd $PROJECT_DIR/backend
python3 -m venv venv
echo "虚拟环境创建完成"
echo ""

echo "[6/8] 安装Python依赖包..."
source venv/bin/activate
pip install --upgrade pip
pip install fastapi uvicorn requests beautifulsoup4 python-docx pyjwt python-multipart
echo "依赖包安装完成"
echo ""

echo "[7/8] 配置systemd服务..."
cat > /etc/systemd/system/wechat-tool.service << 'ENDOFSERVICE'
[Unit]
Description=WeChat Article Tool
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/opt/wechat-article-tool/backend
Environment="PATH=/opt/wechat-article-tool/backend/venv/bin"
ExecStart=/opt/wechat-article-tool/backend/venv/bin/python main.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
ENDOFSERVICE

systemctl daemon-reload
echo "systemd服务配置完成"
echo ""

echo "[8/8] 启动服务..."
systemctl enable wechat-tool
systemctl start wechat-tool
echo "服务启动完成"
echo ""

# 检查服务状态
sleep 2
echo "服务状态检查:"
systemctl status wechat-tool --no-pager -l

echo ""
echo "========================================"
echo "部署完成！"
echo ""
echo "服务信息:"
echo "  - 访问地址: http://150.158.138.150:8801"
echo "  - 服务状态: systemctl status wechat-tool"
echo "  - 查看日志: journalctl -u wechat-tool -f"
echo "  - 重启服务: systemctl restart wechat-tool"
echo "========================================"
