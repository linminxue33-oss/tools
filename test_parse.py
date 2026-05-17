import requests
import sys

print("🧪 测试微信公众号文章抓取工具 API")
print("=" * 50)

# 测试URL
test_url = "https://mp.weixin.qq.com/s/iEGtfKYvObD6dH4CFBsbng"

try:
    print(f"\n1️⃣ 测试解析API...")
    response = requests.post(
        "http://localhost:8080/api/parse",
        json={"url": test_url},
        timeout=30
    )
    
    print(f"   状态码: {response.status_code}")
    
    if response.status_code == 200:
        result = response.json()
        if result.get("success"):
            data = result.get("data", {})
            print(f"   ✅ 解析成功！")
            print(f"   标题: {data.get('title', 'N/A')[:50]}")
            print(f"   发布时间: {data.get('publish_time', 'N/A')}")
            print(f"   正文长度: {len(data.get('text_content', ''))} 字符")
            print(f"   图片数量: {len(data.get('image_urls', []))} 张")
            
            if data.get('text_content') and len(data.get('text_content', '')) > 50:
                print(f"   内容预览: {data.get('text_content', '')[:100]}...")
            else:
                print(f"   ⚠️ 文章内容为空或太短")
        else:
            print(f"   ❌ 解析失败: {result.get('detail')}")
    else:
        print(f"   ❌ 请求失败")
        print(f"   错误: {response.text}")

except requests.exceptions.Timeout:
    print("   ❌ 请求超时")
except requests.exceptions.ConnectionError:
    print("   ❌ 无法连接到服务器，请确保服务已启动")
except Exception as e:
    print(f"   ❌ 发生错误: {e}")

print("\n" + "=" * 50)
print("测试完成")
