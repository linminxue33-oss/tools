$ErrorActionPreference = "Continue"

$serverIP = "150.158.138.150"
$username = "root"
$password = "newland"
$projectDir = "/opt/wechat-article-tool"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "微信公众号文章抓取工具 - 自动部署" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# 检查ssh是否可用
try {
    $sshVersion = ssh -V 2>&1
    Write-Host "[OK] SSH客户端可用" -ForegroundColor Green
} catch {
    Write-Host "[错误] SSH客户端不可用，请安装OpenSSH客户端" -ForegroundColor Red
    exit 1
}

# 创建远程命令脚本
$remoteScript = @"
#!/bin/bash
set -e

echo "========================================"
echo "开始在服务器上执行部署..."
echo "========================================"
echo ""

PROJECT_DIR="$projectDir"

echo "[1/8] 创建项目目录..."
mkdir -p \$PROJECT_DIR
echo "目录创建完成"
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
cd \$PROJECT_DIR
if [ -f "wechat-article-tool.zip" ]; then
    unzip -o wechat-article-tool.zip
    rm -f wechat-article-tool.zip
    echo "项目文件解压完成"
else
    echo "警告: 未找到压缩包"
fi
echo ""

echo "[5/8] 创建Python虚拟环境..."
cd \$PROJECT_DIR/backend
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
WorkingDirectory=$projectDir/backend
Environment="PATH=$projectDir/backend/venv/bin"
ExecStart=$projectDir/backend/venv/bin/python main.py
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
systemctl status wechat-tool --no-pager -l

echo ""
echo "========================================"
echo "部署完成！"
echo ""
echo "服务信息:"
echo "  - 访问地址: http://$serverIP`:8080"
echo "  - 服务状态: systemctl status wechat-tool"
echo "  - 查看日志: journalctl -u wechat-tool -f"
echo "  - 重启服务: systemctl restart wechat-tool"
echo "========================================"
"@

# 保存远程脚本到临时文件
$remoteScript | Out-File -FilePath "remote_deploy.sh" -Encoding utf8

Write-Host ""
Write-Host "===== 部署步骤 =====" -ForegroundColor Cyan
Write-Host ""
Write-Host "步骤1: 上传文件到服务器" -ForegroundColor Yellow
Write-Host "请手动执行以下命令上传文件（在新的PowerShell窗口中执行）:" -ForegroundColor White
Write-Host ""
Write-Host "# 上传压缩包" -ForegroundColor Gray
Write-Host "scp wechat-article-tool.zip root@$serverIP`:$projectDir/" -ForegroundColor Gray
Write-Host ""
Write-Host "# 上传部署脚本" -ForegroundColor Gray
Write-Host "scp remote_deploy.sh root@$serverIP`:$projectDir/" -ForegroundColor Gray
Write-Host ""
Write-Host "步骤2: 连接服务器并执行部署" -ForegroundColor Yellow
Write-Host "ssh root@$serverIP" -ForegroundColor Gray
Write-Host ""
Write-Host "然后在服务器上执行:" -ForegroundColor White
Write-Host "cd $projectDir" -ForegroundColor Gray
Write-Host "chmod +x remote_deploy.sh" -ForegroundColor Gray
Write-Host "./remote_deploy.sh" -ForegroundColor Gray
Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "提示: 当要求输入密码时，请输入: $password" -ForegroundColor Yellow
