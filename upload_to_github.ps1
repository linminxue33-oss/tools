# GitHub上传脚本
# 使用方法：右键点击此文件，选择"使用PowerShell运行"
# 或者在PowerShell中执行：.\upload_to_github.ps1

$ErrorActionPreference = "Stop"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "微信公众号文章抓取工具 - GitHub上传" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# 检查git
try {
    git --version | Out-Null
    Write-Host "[OK] Git已安装" -ForegroundColor Green
} catch {
    Write-Host "[错误] 未检测到Git，请先安装Git" -ForegroundColor Red
    Write-Host "下载地址: https://git-scm.com/download/win" -ForegroundColor Yellow
    Write-Host ""
    Read-Host "按回车退出"
    exit 1
}

# 检查是否已经初始化
if (-not (Test-Path ".git")) {
    Write-Host "[1/5] 初始化Git仓库..." -ForegroundColor Yellow
    git init
    Write-Host "Git仓库初始化完成" -ForegroundColor Green
} else {
    Write-Host "[1/5] Git仓库已存在，跳过初始化" -ForegroundColor Green
}

# 设置远程仓库
Write-Host ""
Write-Host "[2/5] 设置远程仓库..." -ForegroundColor Yellow
git remote remove origin 2>$null
git remote add origin https://github.com/linminxue33-oss/tools.git
Write-Host "远程仓库设置完成" -ForegroundColor Green

# 创建.gitignore文件
Write-Host ""
Write-Host "[3/5] 创建.gitignore文件..." -ForegroundColor Yellow
$gitignore = @"
# Python
__pycache__/
*.py[cod]
*$py.class
venv/
env/

# Database
*.db
*.sqlite
*.sqlite3

# IDE
.vscode/
.idea/
*.swp
*.swo
*~

# OS
.DS_Store
Thumbs.db

# Logs
*.log
"@
$gitignore | Out-File -FilePath ".gitignore" -Encoding utf8
Write-Host ".gitignore创建完成" -ForegroundColor Green

# 添加文件
Write-Host ""
Write-Host "[4/5] 添加文件到暂存区..." -ForegroundColor Yellow
git add .
Write-Host "文件添加完成" -ForegroundColor Green

# 提交
Write-Host ""
Write-Host "[5/5] 提交代码..." -ForegroundColor Yellow
git commit -m "Initial commit: 微信公众号文章抓取工具" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "没有新的更改需要提交" -ForegroundColor Yellow
} else {
    Write-Host "代码提交完成" -ForegroundColor Green
}

# 推送到GitHub
Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "准备推送到GitHub..." -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "请执行以下命令推送到GitHub:" -ForegroundColor Yellow
Write-Host ""
Write-Host "git push -u origin main" -ForegroundColor White
Write-Host ""
Write-Host "或者尝试推送到 master 分支:" -ForegroundColor Yellow
Write-Host "git push -u origin master" -ForegroundColor White
Write-Host ""
Write-Host "注意：如果GitHub需要认证，请输入您的用户名和Personal Access Token" -ForegroundColor Yellow
Write-Host ""
Read-Host "按回车退出"
