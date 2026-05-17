import requests

print("🧪 测试首页访问...")

try:
    response = requests.get("http://localhost:8080/", timeout=10)
    
    print(f"状态码: {response.status_code}")
    print(f"Content-Type: {response.headers.get('Content-Type')}")
    
    if response.status_code == 200:
        content = response.text
        
        if "<html" in content and "<body" in content:
            print("✅ 成功获取 HTML 页面！")
            
            if "微信公众号文章抓取工具" in content:
                print("✅ 页面标题正确！")
            
            print(f"页面大小: {len(content)} 字符")
            print("\n🎉 现在可以直接访问 http://localhost:8080 使用工具了！")
        else:
            print("⚠️ 返回的不是HTML页面")
            print(content[:200])
    else:
        print(f"❌ 访问失败: {response.text}")

except requests.exceptions.Timeout:
    print("❌ 请求超时")
except requests.exceptions.ConnectionError:
    print("❌ 无法连接到服务器，请确保服务已启动")
except Exception as e:
    print(f"❌ 发生错误: {e}")
