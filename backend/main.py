"""
微信公众号文章抓取工具 v0.1 - 用户管理版
包含用户认证和用户管理功能
"""
from fastapi import FastAPI, HTTPException, Depends, status, Header
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from datetime import datetime, timedelta
from typing import Optional
import jwt
import os
import json
from pathlib import Path

from app.spider import (
    extract_biz, fetch_wechat_article, parse_article, 
    export_to_word, export_articles_to_word_zip,
    export_to_txt, export_articles_to_zip
)
from app.auth import UserModel

app = FastAPI(title="微信公众号文章抓取工具 - 用户管理版")

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# JWT配置
SECRET_KEY = "your-secret-key-change-this-in-production"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # 24小时

# 静态文件挂载 - 前端
frontend_path = Path(__file__).parent.parent / "frontend"
if frontend_path.exists():
    app.mount("/static", StaticFiles(directory=str(frontend_path)), name="static")

# Pydantic模型
class LoginRequest(BaseModel):
    phone: str
    password: str

class UserCreateRequest(BaseModel):
    phone: str
    name: str
    password: str
    role: str = "user"
    expire_date: Optional[str] = None

class UserUpdateRequest(BaseModel):
    name: Optional[str] = None
    role: Optional[str] = None
    status: Optional[str] = None
    expire_date: Optional[str] = None

class PasswordUpdateRequest(BaseModel):
    old_password: str
    new_password: str

class UrlRequest(BaseModel):
    url: str

class BatchUrlRequest(BaseModel):
    urls: list[str]

# JWT工具函数
def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    """创建JWT token"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def decode_token(token: str) -> Optional[dict]:
    """解码JWT token"""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except:
        return None

# 依赖项
from fastapi import Header

def get_current_user(authorization: str = Header(None)):
    """获取当前用户"""
    if not authorization:
        raise HTTPException(status_code=401, detail="未登录", headers={"WWW-Authenticate": "Bearer"})
    
    # 从 "Bearer <token>" 中提取token
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="无效的认证格式", headers={"WWW-Authenticate": "Bearer"})
    
    token = authorization[7:]  # 去掉 "Bearer " 前缀
    
    payload = decode_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="无效的token", headers={"WWW-Authenticate": "Bearer"})
    
    user = UserModel.get_user_by_id(payload.get("user_id"))
    if not user:
        raise HTTPException(status_code=401, detail="用户不存在", headers={"WWW-Authenticate": "Bearer"})
    
    # 检查用户状态
    is_valid, _ = UserModel.check_user_status(user)
    if not is_valid:
        raise HTTPException(status_code=401, detail="账号状态异常", headers={"WWW-Authenticate": "Bearer"})
    
    return user

def require_admin(current_user: dict = Depends(get_current_user)):
    """要求管理员权限"""
    if current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail="需要管理员权限")
    return current_user

@app.get("/")
async def root():
    """首页 - 返回前端页面"""
    html_file = frontend_path / "index.html"
    with open(html_file, "r", encoding="utf-8") as f:
        html_content = f.read()
    return HTMLResponse(content=html_content, status_code=200)

@app.get("/login")
async def login_page():
    """登录页面"""
    login_html = frontend_path / "login.html"
    if login_html.exists():
        with open(login_html, "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read(), status_code=200)
    return HTMLResponse(content="<h1>登录页面不存在</h1>", status_code=404)

@app.get("/admin")
async def admin_page():
    """管理页面"""
    admin_html = frontend_path / "admin.html"
    if admin_html.exists():
        with open(admin_html, "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read(), status_code=200)
    return HTMLResponse(content="<h1>管理页面不存在</h1>", status_code=404)

@app.get("/profile")
async def profile_page():
    """个人中心页面"""
    profile_html = frontend_path / "profile.html"
    if profile_html.exists():
        with open(profile_html, "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read(), status_code=200)
    return HTMLResponse(content="<h1>个人中心页面不存在</h1>", status_code=404)

# 认证API
@app.post("/api/auth/login")
async def login(request: LoginRequest):
    """用户登录"""
    user = UserModel.verify_password(request.phone, request.password)
    if not user:
        raise HTTPException(status_code=401, detail="手机号或密码错误")
    
    # 检查用户状态
    is_valid, msg = UserModel.check_user_status(user)
    if not is_valid:
        raise HTTPException(status_code=401, detail=msg)
    
    # 创建token
    access_token = create_access_token(data={"user_id": user["id"], "phone": user["phone"], "role": user["role"]})
    
    return {
        "success": True,
        "data": {
            "token": access_token,
            "user": {
                "id": user["id"],
                "phone": user["phone"],
                "name": user["name"],
                "role": user["role"],
                "status": user["status"],
                "expire_date": user["expire_date"]
            }
        }
    }

@app.post("/api/auth/logout")
async def logout(current_user: dict = Depends(get_current_user)):
    """用户登出"""
    return {"success": True, "message": "登出成功"}

@app.get("/api/auth/me")
async def get_me(current_user: dict = Depends(get_current_user)):
    """获取当前用户信息"""
    return {
        "success": True,
        "data": current_user
    }

@app.get("/api/auth/usage")
async def get_usage(current_user: dict = Depends(get_current_user)):
    """获取当前用户使用情况"""
    from app.spider import rate_limiter
    usage = rate_limiter.get_usage(current_user['id'])
    return {
        "success": True,
        "data": usage
    }

@app.post("/api/auth/password")
async def update_password(
    request: PasswordUpdateRequest,
    current_user: dict = Depends(get_current_user)
):
    """修改密码"""
    user = UserModel.verify_password(current_user["phone"], request.old_password)
    if not user:
        raise HTTPException(status_code=400, detail="原密码错误")
    
    if UserModel.update_password(current_user["id"], request.new_password):
        return {"success": True, "message": "密码修改成功"}
    raise HTTPException(status_code=500, detail="密码修改失败")

# 用户管理API（仅管理员）
@app.get("/api/admin/users")
async def get_users(current_user: dict = Depends(require_admin)):
    """获取所有用户列表"""
    users = UserModel.get_all_users()
    return {"success": True, "data": users}

@app.post("/api/admin/users")
async def create_user(
    request: UserCreateRequest,
    current_user: dict = Depends(require_admin)
):
    """创建用户"""
    try:
        user = UserModel.create_user(
            phone=request.phone,
            name=request.name,
            password=request.password,
            role=request.role,
            expire_date=request.expire_date
        )
        return {"success": True, "data": user, "message": "用户创建成功"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.put("/api/admin/users/{user_id}")
async def update_user(
    user_id: int,
    request: UserUpdateRequest,
    current_user: dict = Depends(require_admin)
):
    """更新用户信息"""
    if UserModel.update_user(
        user_id,
        name=request.name,
        role=request.role,
        status=request.status,
        expire_date=request.expire_date
    ):
        return {"success": True, "message": "用户更新成功"}
    raise HTTPException(status_code=500, detail="用户更新失败")

@app.put("/api/admin/users/{user_id}/password")
async def admin_update_password(
    user_id: int,
    new_password: str,
    current_user: dict = Depends(require_admin)
):
    """管理员重置用户密码"""
    if user_id == current_user["id"]:
        raise HTTPException(status_code=400, detail="不能重置自己的密码")
    
    if UserModel.update_password(user_id, new_password):
        return {"success": True, "message": "密码重置成功"}
    raise HTTPException(status_code=500, detail="密码重置失败")

@app.delete("/api/admin/users/{user_id}")
async def delete_user(
    user_id: int,
    current_user: dict = Depends(require_admin)
):
    """删除用户"""
    if user_id == current_user["id"]:
        raise HTTPException(status_code=400, detail="不能删除自己")
    
    if UserModel.delete_user(user_id):
        return {"success": True, "message": "用户删除成功"}
    raise HTTPException(status_code=500, detail="用户删除失败")

# 文章解析API（需要登录）
@app.post("/api/parse")
async def parse_article_api(
    request: UrlRequest,
    current_user: dict = Depends(get_current_user)
):
    """解析微信文章"""
    url = request.url.strip()
    
    if not url:
        raise HTTPException(status_code=400, detail="请输入文章链接")
    
    if "mp.weixin.qq.com" not in url:
        raise HTTPException(status_code=400, detail="请输入有效的微信公众号文章链接")
    
    biz = extract_biz(url)
    html_content = fetch_wechat_article(url, user_id=current_user['id'])
    if not html_content:
        raise HTTPException(status_code=500, detail="文章抓取失败，请稍后重试或文章需要登录才能访问")
    
    article_data = parse_article(html_content)
    if not article_data:
        raise HTTPException(status_code=500, detail="文章解析失败，页面结构可能已更新")
    
    article_data["biz"] = biz
    article_data["url"] = url
    
    return {"success": True, "data": article_data}

@app.post("/api/parse/batch")
async def parse_articles_batch_api(
    request: BatchUrlRequest,
    current_user: dict = Depends(get_current_user)
):
    """批量解析多个微信文章 - 合规版本"""
    urls = [url.strip() for url in request.urls if url.strip()]
    
    if not urls:
        raise HTTPException(status_code=400, detail="请提供至少一个文章链接")
    
    if len(urls) > 20:
        raise HTTPException(
            status_code=400, 
            detail="单次批量请求上限20篇，超限将被自动截断。建议分开多次请求，遵守平台规则。"
        )
    
    print(f"[合规提示] 批量解析请求: {len(urls)} 篇，请确保仅用于个人学习研究")
    
    results = []
    failed = []
    
    for url in urls:
        try:
            if "mp.weixin.qq.com" not in url:
                failed.append({"url": url, "error": "无效的微信公众号文章链接"})
                continue
            
            biz = extract_biz(url)
            html_content = fetch_wechat_article(url, user_id=current_user['id'])
            
            if not html_content:
                failed.append({"url": url, "error": "文章抓取失败或已达今日上限(50篇/天)"})
                continue
            
            article_data = parse_article(html_content)
            if not article_data:
                failed.append({"url": url, "error": "文章解析失败"})
                continue
            
            article_data["biz"] = biz
            article_data["url"] = url
            results.append(article_data)
            
        except Exception as e:
            failed.append({"url": url, "error": str(e)})
    
    return {
        "success": True,
        "data": {
            "total": len(urls),
            "success_count": len(results),
            "failed_count": len(failed),
            "articles": results,
            "failed": failed
        }
    }

@app.post("/api/parse/batch/sse")
async def parse_articles_batch_sse(
    request: BatchUrlRequest,
    authorization: str = Header(None)
):
    """批量解析多个微信文章 - SSE实时进度版本"""
    urls = [url.strip() for url in request.urls if url.strip()]
    
    async def generate():
        if not urls:
            yield f"data: {json.dumps({'type': 'error', 'message': '请提供至少一个文章链接'})}\n\n"
            return
        
        if len(urls) > 20:
            yield f"data: {json.dumps({'type': 'error', 'message': '单次批量请求上限20篇'})}\n\n"
            return
        
        # 验证token
        if not authorization or not authorization.startswith("Bearer "):
            yield f"data: {json.dumps({'type': 'error', 'message': '未登录'})}\n\n"
            return
        
        token = authorization[7:]
        payload = decode_token(token)
        if not payload:
            yield f"data: {json.dumps({'type': 'error', 'message': '无效的token'})}\n\n"
            return
        
        current_user = UserModel.get_user_by_id(payload.get("user_id"))
        if not current_user:
            yield f"data: {json.dumps({'type': 'error', 'message': '用户不存在'})}\n\n"
            return
        
        print(f"[合规提示] 批量解析请求: {len(urls)} 篇，请确保仅用于个人学习研究")
        
        results = []
        failed = []
        total = len(urls)
        
        for index, url in enumerate(urls, 1):
            try:
                # 推送进度
                yield f"data: {json.dumps({'type': 'progress', 'current': index, 'total': total, 'url': url})}\n\n"
                
                if "mp.weixin.qq.com" not in url:
                    failed.append({"url": url, "error": "无效的微信公众号文章链接"})
                    yield f"data: {json.dumps({'type': 'failed', 'url': url, 'error': '无效的微信公众号文章链接'})}\n\n"
                    continue
                
                biz = extract_biz(url)
                html_content = fetch_wechat_article(url, user_id=current_user['id'])
                
                if not html_content:
                    failed.append({"url": url, "error": "文章抓取失败或已达今日上限(50篇/天)"})
                    yield f"data: {json.dumps({'type': 'failed', 'url': url, 'error': '文章抓取失败或已达今日上限(50篇/天)'})}\n\n"
                    continue
                
                article_data = parse_article(html_content)
                if not article_data:
                    failed.append({"url": url, "error": "文章解析失败"})
                    yield f"data: {json.dumps({'type': 'failed', 'url': url, 'error': '文章解析失败'})}\n\n"
                    continue
                
                article_data["biz"] = biz
                article_data["url"] = url
                results.append(article_data)
                yield f"data: {json.dumps({'type': 'success', 'url': url, 'data': article_data})}\n\n"
                
            except Exception as e:
                failed.append({"url": url, "error": str(e)})
                yield f"data: {json.dumps({'type': 'failed', 'url': url, 'error': str(e)})}\n\n"
        
        # 推送最终结果
        yield f"data: {json.dumps({'type': 'complete', 'total': total, 'success_count': len(results), 'failed_count': len(failed), 'articles': results, 'failed': failed})}\n\n"
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )

# 导出API（需要登录）
@app.post("/api/export/word")
async def export_word_api(
    request: UrlRequest,
    current_user: dict = Depends(get_current_user)
):
    """导出为Word"""
    url = request.url.strip()
    html_content = fetch_wechat_article(url, user_id=current_user['id'], skip_wait=True)
    article_data = parse_article(html_content)
    
    if not article_data:
        raise HTTPException(status_code=500, detail="导出失败，无法解析文章")
    
    article_data["url"] = url
    word_file = export_to_word(article_data)
    
    return StreamingResponse(
        word_file,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": "attachment; filename=article.docx"}
    )

@app.post("/api/export/word/batch")
async def export_word_batch_api(
    request: BatchUrlRequest,
    current_user: dict = Depends(get_current_user)
):
    """批量导出为Word并压缩成zip"""
    urls = [url.strip() for url in request.urls if url.strip()]
    
    if not urls:
        raise HTTPException(status_code=400, detail="请提供至少一个文章链接")
    
    articles = []
    for url in urls:
        try:
            html_content = fetch_wechat_article(url, user_id=current_user['id'], skip_wait=True)
            article_data = parse_article(html_content)
            if article_data:
                article_data["url"] = url
                articles.append(article_data)
        except:
            continue
    
    if not articles:
        raise HTTPException(status_code=500, detail="没有可导出的文章")
    
    zip_file = export_articles_to_word_zip(articles)
    
    filename = f"articles_batch_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip"
    
    return StreamingResponse(
        zip_file,
        media_type="application/zip",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

@app.post("/api/export/txt")
async def export_txt_api(
    request: UrlRequest,
    current_user: dict = Depends(get_current_user)
):
    """导出为txt"""
    url = request.url.strip()
    html_content = fetch_wechat_article(url, user_id=current_user['id'], skip_wait=True)
    article_data = parse_article(html_content)
    
    if not article_data:
        raise HTTPException(status_code=500, detail="导出失败，无法解析文章")
    
    article_data["url"] = url
    txt_file = export_to_txt(article_data)
    
    return StreamingResponse(
        txt_file,
        media_type="text/plain; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=article.txt"}
    )

@app.post("/api/export/txt/batch")
async def export_txt_batch_api(
    request: BatchUrlRequest,
    current_user: dict = Depends(get_current_user)
):
    """批量导出为txt并压缩成zip"""
    urls = [url.strip() for url in request.urls if url.strip()]
    
    if not urls:
        raise HTTPException(status_code=400, detail="请提供至少一个文章链接")
    
    articles = []
    for url in urls:
        try:
            html_content = fetch_wechat_article(url, user_id=current_user['id'], skip_wait=True)
            article_data = parse_article(html_content)
            if article_data:
                article_data["url"] = url
                articles.append(article_data)
        except:
            continue
    
    if not articles:
        raise HTTPException(status_code=500, detail="没有可导出的文章")
    
    zip_file = export_articles_to_zip(articles)
    
    filename = f"articles_batch_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip"
    
    return StreamingResponse(
        zip_file,
        media_type="application/zip",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8801)
