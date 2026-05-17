
import re
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse, parse_qs
import io
from docx import Document
from docx.shared import Inches
import tempfile
import os
import zipfile
from datetime import datetime
import time
import random
from collections import deque
from threading import Lock

try:
    from weasyprint import HTML
    WEASYPRINT_AVAILABLE = True
except (ImportError, OSError) as e:
    print(f"WeasyPrint 不可用: {e}")
    print("PDF导出功能暂时不可用，请安装 GTK3 库或使用 Word 导出")
    WEASYPRINT_AVAILABLE = False

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/115.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Safari/605.1.15",
]

class RateLimiter:
    """请求频率限制器 - 按用户独立限制"""
    def __init__(self, min_interval=30, max_interval=60):
        self.min_interval = min_interval
        self.max_interval = max_interval
        self.lock = Lock()
        self.user_state = {}  # {user_id: {last_time, count, day_start}}
        self.html_cache = {}  # url -> html_content 缓存已抓取的文章
    
    def _get_user_state(self, user_id):
        """获取或初始化用户状态"""
        if user_id not in self.user_state:
            self.user_state[user_id] = {
                'last_time': 0,
                'count': 0,
                'day_start': datetime.now().date()
            }
        return self.user_state[user_id]
    
    def wait(self, user_id):
        """等待适当的间隔 - 按用户独立计时"""
        with self.lock:
            state = self._get_user_state(user_id)
            now = time.time()
            
            if datetime.now().date() != state['day_start']:
                state['count'] = 0
                state['day_start'] = datetime.now().date()
            
            elapsed = now - state['last_time']
            
            if elapsed < self.min_interval:
                wait_time = self.min_interval + random.uniform(0, self.max_interval - self.min_interval)
                print(f"[安全爬取] 用户 {user_id} 等待 {wait_time:.1f} 秒...")
                time.sleep(wait_time)
            
            state['last_time'] = time.time()
            state['count'] += 1
    
    def can_request(self, user_id):
        """检查是否可以发起请求 - 按用户独立限制"""
        with self.lock:
            state = self._get_user_state(user_id)
            
            if datetime.now().date() != state['day_start']:
                state['count'] = 0
                state['day_start'] = datetime.now().date()
            
            return state['count'] < 50
    
    def get_usage(self, user_id):
        """获取用户使用情况"""
        with self.lock:
            state = self._get_user_state(user_id)
            
            if datetime.now().date() != state['day_start']:
                state['count'] = 0
                state['day_start'] = datetime.now().date()
            
            return {
                'used': state['count'],
                'remaining': 50 - state['count'],
                'limit': 50,
                'day': str(state['day_start'])
            }

rate_limiter = RateLimiter(min_interval=10, max_interval=20)

def get_random_headers():
    """获取随机请求头"""
    return {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
        "Referer": "https://mp.weixin.qq.com/",
        "Upgrade-Insecure-Requests": "1",
        "Cache-Control": "max-age=0",
    }

def safe_request(url, max_retries=3, timeout=30):
    """安全的请求方法，带重试机制"""
    for attempt in range(max_retries):
        try:
            headers = get_random_headers()
            
            response = requests.get(url, headers=headers, timeout=timeout)
            
            if response.status_code == 200:
                response.encoding = "utf-8"
                return response.text
            
            elif response.status_code == 403:
                print(f"[警告] 请求被拒绝(403)，尝试第 {attempt + 1} 次...")
                backoff = (2 ** attempt) + random.uniform(0, 5)
                print(f"[安全爬取] 等待 {backoff:.1f} 秒后重试...")
                time.sleep(backoff)
            
            elif response.status_code == 429:
                print(f"[警告] 请求过于频繁(429)，等待更长时间...")
                backoff = (2 ** attempt) * 10 + random.uniform(0, 10)
                print(f"[安全爬取] 等待 {backoff:.1f} 秒后重试...")
                time.sleep(backoff)
            
            else:
                print(f"[警告] 请求失败({response.status_code})，尝试第 {attempt + 1} 次...")
                time.sleep(2 ** attempt + random.uniform(0, 3))
        
        except requests.exceptions.Timeout:
            print(f"[警告] 请求超时，尝试第 {attempt + 1} 次...")
            time.sleep(2 ** attempt + random.uniform(0, 3))
        
        except requests.exceptions.RequestException as e:
            print(f"[错误] 请求异常: {e}，尝试第 {attempt + 1} 次...")
            time.sleep(2 ** attempt + random.uniform(0, 3))
    
    print(f"[错误] 请求失败，已达最大重试次数 {max_retries}")
    return None

def extract_biz(url):
    """从微信文章链接中提取biz参数"""
    parsed = urlparse(url)
    query = parse_qs(parsed.query)
    biz_list = query.get("__biz", [])
    if biz_list:
        return biz_list[0]
    return None

def fetch_wechat_article(url, user_id=None, skip_wait=False):
    """抓取微信公众号文章内容（安全版本 - 按用户限制）
    
    Args:
        url: 文章链接
        user_id: 用户ID
        skip_wait: 是否跳过等待间隔（用于导出时，已解析过的文章不需要再等）
    """
    if user_id is None:
        user_id = "default"
    
    # 检查缓存，避免重复抓取
    if url in rate_limiter.html_cache:
        print(f"[缓存命中] 用户 {user_id} 直接使用缓存: {url}")
        return rate_limiter.html_cache[url]
    
    print(f"[安全爬取] 用户 {user_id} 正在抓取: {url}")
    
    if not rate_limiter.can_request(user_id):
        print(f"[警告] 用户 {user_id} 今日请求次数已达上限（50次/天），请明天再试或联系管理员")
        return None
    
    # 只有不跳过等待时才执行频率限制
    if not skip_wait:
        rate_limiter.wait(user_id)
    
    html_content = safe_request(url)
    
    # 缓存抓取结果
    if html_content:
        rate_limiter.html_cache[url] = html_content
    
    return html_content

def parse_article(html_content):
    """解析微信文章内容"""
    if not html_content:
        return None
    
    soup = BeautifulSoup(html_content, "lxml")
    
    title = ""
    title_tag = soup.find("h1", class_="rich_media_title")
    if not title_tag:
        title_tag = soup.find("h2", id="activity-name")
    if not title_tag:
        title_tag = soup.find("meta", property="og:title")
    if title_tag:
        if title_tag.name == "meta":
            title = title_tag.get("content", "")
        else:
            title = title_tag.get_text(strip=True)
    
    publish_time = ""
    time_tag = soup.find("em", id="post-date")
    if not time_tag:
        time_tag = soup.find("span", class_="rich_media_meta_text")
    if time_tag:
        publish_time = time_tag.get_text(strip=True)
    
    content_div = None
    
    selectors = [
        ("div", "rich_media_content"),
        ("div", "id", "js_content"),
        ("div", "class", "article-content"),
        ("div", "class", "entry-content"),
        ("section", "class", "article-content"),
    ]
    
    for tag, *args in selectors:
        if len(args) == 2 and args[0] == "class":
            content_div = soup.find(tag, class_=args[1])
        elif len(args) == 2 and args[0] == "id":
            content_div = soup.find(tag, id=args[1])
        if content_div:
            break
    
    if not content_div:
        for div in soup.find_all("div"):
            div_class = div.get("class", [])
            if any("content" in str(c).lower() for c in div_class):
                if div.get_text(strip=True):
                    content_div = div
                    break
    
    if not content_div:
        for section in soup.find_all("section"):
            section_style = section.get("style", "")
            if "padding" in section_style or "margin" in section_style:
                if section.get_text(strip=True) and len(section.get_text(strip=True)) > 100:
                    content_div = section
                    break
    
    if not content_div:
        print("警告：无法找到文章内容区域")
        return {
            "title": title,
            "publish_time": publish_time,
            "text_content": "文章内容解析失败",
            "html_content": "<p>文章内容解析失败，请尝试使用Word导出功能</p>",
            "image_urls": []
        }
    
    for element in content_div.find_all(class_=re.compile(r"like|comment|share|qrcode|qr_code|footer|header|related|recommend|ad|advertisement")):
        element.decompose()
    
    for element in content_div.find_all("script"):
        element.decompose()
    
    for element in content_div.find_all("style"):
        element.decompose()
    
    for img in content_div.find_all("img"):
        if not img.get("src"):
            data_src = img.get("data-src")
            if data_src:
                img["src"] = data_src
    
    image_urls = []
    for img in content_div.find_all("img"):
        src = img.get("src") or img.get("data-src")
        if src and src not in image_urls:
            image_urls.append(src)
    
    text_content = content_div.get_text("\n", strip=True)
    html_content_clean = str(content_div)
    
    print(f"[成功] 文章解析完成: {title}")
    
    return {
        "title": title,
        "publish_time": publish_time,
        "text_content": text_content,
        "html_content": html_content_clean,
        "image_urls": image_urls
    }

def download_image(url):
    """下载图片"""
    try:
        response = requests.get(url, headers={"User-Agent": random.choice(USER_AGENTS)}, timeout=10)
        return response.content
    except:
        return None

def export_to_word(article_data):
    """导出为Word文档"""
    doc = Document()
    
    if article_data.get("title"):
        doc.add_heading(article_data["title"], 0)
    
    if article_data.get("publish_time"):
        doc.add_paragraph(f"发布时间: {article_data['publish_time']}")
        doc.add_paragraph("")
    
    soup = BeautifulSoup(article_data["html_content"], "lxml")
    
    for element in soup.find_all(["p", "img", "h1", "h2", "h3", "h4", "h5", "h6"]):
        if element.name == "img":
            src = element.get("data-src") or element.get("src")
            if src:
                img_bytes = download_image(src)
                if img_bytes:
                    with tempfile.NamedTemporaryFile(delete=False, suffix=".jpg") as f:
                        f.write(img_bytes)
                        temp_path = f.name
                    try:
                        doc.add_picture(temp_path, width=Inches(6))
                    except:
                        pass
                    finally:
                        if os.path.exists(temp_path):
                            os.unlink(temp_path)
        elif element.name in ["h1", "h2", "h3", "h4", "h5", "h6"]:
            level = int(element.name[1])
            doc.add_heading(element.get_text(strip=True), level=level)
        else:
            text = element.get_text(strip=True)
            if text:
                doc.add_paragraph(text)
    
    output = io.BytesIO()
    doc.save(output)
    output.seek(0)
    return output

def export_articles_to_word_zip(articles):
    """批量导出多个文章为word并压缩成zip"""
    output = io.BytesIO()
    
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as zipf:
        for idx, article in enumerate(articles, 1):
            title = article.get("title", f"文章{idx}")
            safe_title = sanitize_filename(title)
            filename = f"{idx:03d}_{safe_title}.docx"
            
            doc = Document()
            if article.get("title"):
                doc.add_heading(article["title"], 0)
            
            if article.get("publish_time"):
                doc.add_paragraph(f"发布时间：{article['publish_time']}")
            
            if article.get("url"):
                doc.add_paragraph(f"链接：{article['url']}")
            
            doc.add_paragraph("")
            
            soup = BeautifulSoup(article["html_content"], "lxml")
            
            for element in soup.find_all(["p", "img", "h1", "h2", "h3", "h4", "h5", "h6"]):
                if element.name == "img":
                    src = element.get("data-src") or element.get("src")
                    if src:
                        img_bytes = download_image(src)
                        if img_bytes:
                            with tempfile.NamedTemporaryFile(delete=False, suffix=".jpg") as f:
                                f.write(img_bytes)
                                temp_path = f.name
                            try:
                                doc.add_picture(temp_path, width=Inches(6))
                            except:
                                pass
                            finally:
                                if os.path.exists(temp_path):
                                    os.unlink(temp_path)
                elif element.name in ["h1", "h2", "h3", "h4", "h5", "h6"]:
                    level = int(element.name[1])
                    doc.add_heading(element.get_text(strip=True), level=level)
                else:
                    text = element.get_text(strip=True)
                    if text:
                        doc.add_paragraph(text)
            
            word_buffer = io.BytesIO()
            doc.save(word_buffer)
            word_buffer.seek(0)
            
            zipf.writestr(filename, word_buffer.getvalue())
    
    output.seek(0)
    return output

def sanitize_filename(filename):
    """清理文件名，移除非法字符"""
    invalid_chars = ['<', '>', ':', '"', '/', '\\', '|', '?', '*']
    for char in invalid_chars:
        filename = filename.replace(char, '_')
    filename = filename.strip()
    if not filename:
        filename = "文章"
    return filename[:100]

def export_to_txt(article_data):
    """导出为txt文档"""
    output = io.StringIO()
    title = article_data.get("title", "无标题")
    publish_time = article_data.get("publish_time", "")
    url = article_data.get("url", "")
    
    output.write(f"标题：{title}\n")
    if publish_time:
        output.write(f"发布时间：{publish_time}\n")
    if url:
        output.write(f"链接：{url}\n")
    output.write("="*80 + "\n\n")
    
    text_content = article_data.get("text_content", "")
    if text_content:
        output.write(text_content)
    
    output_str = output.getvalue()
    output.close()
    
    return io.BytesIO(output_str.encode("utf-8"))

def export_articles_to_zip(articles):
    """批量导出多个文章为txt并压缩成zip"""
    output = io.BytesIO()
    
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as zipf:
        for idx, article in enumerate(articles, 1):
            title = article.get("title", f"文章{idx}")
            safe_title = sanitize_filename(title)
            filename = f"{idx:03d}_{safe_title}.txt"
            
            txt_content = io.StringIO()
            txt_content.write(f"标题：{title}\n")
            
            if article.get("publish_time"):
                txt_content.write(f"发布时间：{article['publish_time']}\n")
            if article.get("url"):
                txt_content.write(f"链接：{article['url']}\n")
            txt_content.write("="*80 + "\n\n")
            
            text_content = article.get("text_content", "")
            if text_content:
                txt_content.write(text_content)
            
            txt_bytes = txt_content.getvalue().encode("utf-8")
            zipf.writestr(filename, txt_bytes)
            txt_content.close()
    
    output.seek(0)
    return output
