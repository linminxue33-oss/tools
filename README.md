# 微信公众号文章抓取工具

一个功能完整的微信公众号文章批量导出工具，支持导出为Word和TXT格式。

## ✨ 功能特点

- 🔐 **用户认证系统** - 支持手机号/密码登录，支持管理员和普通用户权限
- 📄 **批量导出Word** - 支持批量导出微信文章为Word文档（zip压缩包）
- 📝 **批量导出TXT** - 支持批量导出微信文章为TXT格式（zip压缩包）
- ⚡ **智能抓取** - 自动频率控制，内置缓存机制，避免重复抓取
- 📊 **使用统计** - 显示每日剩余配额，已使用数量
- 👤 **个人中心** - 查看账户信息，修改密码，有效期显示
- 🔒 **风控措施** - 每用户每天50篇限额，10-20秒随机抓取间隔

## 🚀 快速开始

### 环境要求
- Python 3.7+
- uvicorn
- fastapi
- python-docx
- requests
- beautifulsoup4

### 安装依赖

```bash
cd backend
pip install -r requirements.txt
```

### 启动服务

```bash
cd backend
python main.py
```

服务启动后访问：**http://localhost:8801**

### 默认管理员账号
- 手机号：`13800138000`
- 密码：`admin123`

## 📖 使用说明

### 批量导出
1. 粘贴多个微信文章链接（每行一个）
2. 点击「批量导出Word」或「批量导出TXT」
3. 等待处理完成，自动下载压缩包

### 单篇导出
1. 切换到「单篇导出」标签
2. 粘贴单个微信文章链接
3. 点击「导出Word」或「导出TXT」

## ⚙️ 系统配置

### 频率限制
- **最大间隔**: 20秒
- **最小间隔**: 10秒
- **每日限额**: 50篇/用户

### 批量限制
- **单次最大**: 20篇

## 🏗️ 项目结构

```
wechat-article-tool/
├── backend/                 # 后端代码
│   ├── main.py             # FastAPI主程序
│   ├── app/                # 应用模块
│   │   ├── auth.py         # 用户认证和数据库
│   │   └── spider.py       # 爬虫和导出逻辑
│   ├── requirements.txt    # Python依赖
│   └── users.db           # SQLite数据库
└── frontend/              # 前端页面
    ├── index.html         # 主页面
    ├── login.html         # 登录页
    ├── profile.html       # 个人中心
    └── admin.html         # 管理后台
```

## 🔧 API接口

### 认证相关
- `POST /api/auth/login` - 用户登录
- `GET /api/auth/me` - 获取当前用户信息
- `GET /api/auth/usage` - 获取使用情况
- `POST /api/auth/password` - 修改密码

### 导出相关
- `POST /api/export/word` - 单篇导出Word
- `POST /api/export/txt` - 单篇导出TXT
- `POST /api/export/word/batch` - 批量导出Word
- `POST /api/export/txt/batch` - 批量导出TXT

### 管理后台（管理员权限）
- `GET /api/admin/users` - 获取用户列表
- `POST /api/admin/users` - 创建用户
- `PUT /api/admin/users/{id}` - 更新用户信息
- `PUT /api/admin/users/{id}/password` - 重置用户密码

## 📝 更新日志

### v0.1
- ✅ 用户认证和权限管理
- ✅ 批量导出Word/TXT
- ✅ 个人中心和密码修改
- ✅ 使用配额统计
- ✅ 频率控制和缓存机制
- ✅ 管理员后台

## ⚠️ 免责声明

1. 本工具仅供个人学习和资料整理使用
2. 请勿用于商业用途或侵犯他人知识产权
3. 请遵守微信公众号平台相关规定
4. 使用本工具产生的任何风险由用户自行承担

## 📄 License

MIT License
