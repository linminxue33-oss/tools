import requests
import sys

try:
    response = requests.get("http://localhost:8080/")
    print(f"状态码: {response.status_code}")
    print(f"Content-Type: {response.headers.get('Content-Type', 'N/A')}")
    print("\n--- 内容预览 (前1000字符) ---")
    print(response.text[:1000])
    
    if "微信公众号" in response.text:
        print("\n✅ HTML内容正确！")
    else:
        print("\n❌ HTML内容不正确")
        
except Exception as e:
    print(f"请求失败: {e}")
    sys.exit(1)
