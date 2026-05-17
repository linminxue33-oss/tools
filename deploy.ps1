$ErrorActionPreference = "Stop"

$serverIP = "150.158.138.150"
$username = "root"
$password = "newland"
$projectDir = "/opt/wechat-article-tool"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "开始部署微信公众号文章抓取工具" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

Write-Host "[1/7] 创建项目压缩包..." -ForegroundColor Yellow
if (Test-Path "wechat-article-tool.zip") {
    Remove-Item "wechat-article-tool.zip" -Force
}
Compress-Archive -Path "backend", "frontend" -DestinationPath "wechat-article-tool.zip"
Write-Host "压缩包创建完成" -ForegroundColor Green

Write-Host ""
Write-Host "[2/7] 上传文件到服务器..." -ForegroundColor Yellow

$scpCmd = @"
`$username = '$username'
`$serverIP = '$serverIP'
`$password = '$password'
`$projectDir = '$projectDir'

Install-Module -Name Posh-SSH -Force -Confirm:`$false
`$secpasswd = ConvertTo-SecureString `$password -AsPlainText -Force
`$credential = New-Object System.Management.Automation.PSCredential (`$username, `$secpasswd)
Set-SCPFile -ComputerName `$serverIP -Credential `$credential -LocalFile 'wechat-article-tool.zip' -RemoteFile '/root/' -AcceptKey
"@

Write-Host "请手动执行SSH连接..." -ForegroundColor Yellow

Write-Host ""
Write-Host "===== 请手动执行以下命令完成部署 =====" -ForegroundColor Cyan
Write-Host ""
Write-Host "1. 连接服务器:" -ForegroundColor White
Write-Host "   ssh root@150.158.138.150" -ForegroundColor Gray
Write-Host "   密码: newland" -ForegroundColor Gray
Write-Host ""
Write-Host "2. 在服务器上执行以下命令:" -ForegroundColor White
Write-Host ""
Write-Host "mkdir -p /opt/wechat-article-tool" -ForegroundColor Gray
Write-Host "cd /opt/wechat-article-tool" -ForegroundColor Gray
Write-Host ""
Write-Host "3. 然后在本地另开一个窗口，使用scp上传文件:" -ForegroundColor White
Write-Host "   scp wechat-article-tool.zip root@150.158.138.150:/opt/wechat-article-tool/" -ForegroundColor Gray
Write-Host ""
Write-Host "4. 回到服务器终端执行:" -ForegroundColor White

$deployCommands = @"
cd /opt/wechat-article-tool
unzip -o wechat-article-tool.zip
rm -f wechat-article-tool.zip

# 安装Python环境
apt update
apt install -y python3 python3-pip python3-venv

# 创建虚拟环境
cd /opt/wechat-article-tool/backend
python3 -m venv venv
source venv/bin/activate

# 安装依赖
pip install --upgrade pip
pip install -r requirements.txt

# 创建systemd服务
cat > /etc/systemd/system/wechat-tool.service << 'EOF'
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
EOF

# 重新加载systemd
systemctl daemon-reload

# 启用并启动服务
systemctl enable wechat-tool
systemctl start wechat-tool

# 检查服务状态
systemctl status wechat-tool

# 开放防火墙端口
ufw allow 8080/tcp

echo ""
echo "========================================"
echo "部署完成！"
echo "服务地址: http://150.158.138.150:8080"
echo "查看日志: journalctl -u wechat-tool -f"
echo "========================================"
"@

Write-Host $deployCommands -ForegroundColor Gray
Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
