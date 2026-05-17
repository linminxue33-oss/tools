"""
初始化管理员账户
"""
from app.auth import UserModel

def init_admin():
    """初始化管理员账户"""
    try:
        # 尝试创建管理员账户
        admin = UserModel.create_user(
            phone="13800138000",
            name="管理员",
            password="admin123",
            role="admin",
            expire_date=None
        )
        print("✅ 管理员账户创建成功！")
        print(f"手机号: 13800138000")
        print(f"密码: admin123")
        print("请及时修改默认密码！")
    except ValueError as e:
        if "已存在" in str(e):
            print("ℹ️ 管理员账户已存在")
        else:
            raise

if __name__ == "__main__":
    init_admin()
