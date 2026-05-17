import requests

test_url = "https://mp.weixin.qq.com/s/iEGtfKYvObD6dH4CFBsbng"

print("🧪 测试Word导出功能...")

try:
    response = requests.post(
        "http://localhost:8080/api/export/word",
        json={"url": test_url},
        timeout=60
    )
    
    print(f"状态码: {response.status_code}")
    
    if response.status_code == 200:
        content_type = response.headers.get('Content-Type', '')
        print(f"Content-Type: {content_type}")
        
        # 保存文件
        with open("d:\\AI\\wechat-article-tool\\test_article.docx", "wb") as f:
            f.write(response.content)
        
        print(f"✅ Word文件已保存到: d:\\AI\\wechat-article-tool\\test_article.docx")
        print(f"文件大小: {len(response.content)} 字节")
        
        # 检查文件头
        if response.content[:4] == b'PK\x03\x04':
            print("✅ 文件格式正确（ZIP/DOCX格式）")
        else:
            print("⚠️ 文件格式可能不正确")
    else:
        print(f"❌ 导出失败: {response.text}")

except Exception as e:
    print(f"❌ 发生错误: {e}")
