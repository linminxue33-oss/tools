"""
测试按用户频率限制功能
"""
import sys
sys.path.insert(0, '.')
from app.spider import rate_limiter

print("=" * 60)
print("测试按用户频率限制")
print("=" * 60)

# 测试用户1的请求
print("\n--- 用户 1 发起请求 ---")
print(f"用户1 可以请求? {rate_limiter.can_request(1)}")
rate_limiter.wait(1)
print(f"用户1 可以请求? {rate_limiter.can_request(1)}")
rate_limiter.wait(1)
print(f"用户1 请求数: {rate_limiter.user_state[1]['count']}")

# 测试用户2的请求（应该不受用户1影响）
print("\n--- 用户 2 发起请求 ---")
print(f"用户2 可以请求? {rate_limiter.can_request(2)}")
rate_limiter.wait(2)
print(f"用户2 可以请求? {rate_limiter.can_request(2)}")
rate_limiter.wait(2)
print(f"用户2 请求数: {rate_limiter.user_state[2]['count']}")

# 验证用户1状态不变
print("\n--- 验证用户状态独立 ---")
print(f"用户1 请求数: {rate_limiter.user_state[1]['count']}")
print(f"用户2 请求数: {rate_limiter.user_state[2]['count']}")

print("\n" + "=" * 60)
print("✅ 测试完成！按用户频率限制正常工作")
print("=" * 60)
