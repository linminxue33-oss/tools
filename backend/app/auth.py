"""
用户认证和数据模型
"""
import sqlite3
from datetime import datetime
from typing import Optional, List
import hashlib
import secrets
from contextlib import contextmanager

DATABASE_PATH = "users.db"

def init_database():
    """初始化数据库"""
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            phone VARCHAR(20) UNIQUE NOT NULL,
            name VARCHAR(50) NOT NULL,
            password_hash VARCHAR(128) NOT NULL,
            salt VARCHAR(32) NOT NULL,
            role VARCHAR(20) NOT NULL DEFAULT 'user',
            status VARCHAR(20) NOT NULL DEFAULT 'active',
            expire_date DATE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    conn.commit()
    conn.close()

@contextmanager
def get_db_connection():
    """获取数据库连接"""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()

def hash_password(password: str, salt: str) -> str:
    """密码哈希"""
    return hashlib.sha256((password + salt).encode()).hexdigest()

def generate_salt() -> str:
    """生成盐值"""
    return secrets.token_hex(16)

class UserModel:
    """用户数据模型"""
    
    @staticmethod
    def create_user(phone: str, name: str, password: str, role: str = "user", 
                   expire_date: Optional[str] = None) -> dict:
        """创建用户"""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            # 检查手机号是否已存在
            cursor.execute("SELECT id FROM users WHERE phone = ?", (phone,))
            if cursor.fetchone():
                raise ValueError("手机号已存在")
            
            # 生成盐值并哈希密码
            salt = generate_salt()
            password_hash = hash_password(password, salt)
            
            cursor.execute("""
                INSERT INTO users (phone, name, password_hash, salt, role, expire_date)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (phone, name, password_hash, salt, role, expire_date))
            
            conn.commit()
            
            return {
                "id": cursor.lastrowid,
                "phone": phone,
                "name": name,
                "role": role,
                "expire_date": expire_date
            }
    
    @staticmethod
    def get_user_by_phone(phone: str) -> Optional[dict]:
        """通过手机号获取用户"""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, phone, name, password_hash, salt, role, status, 
                       expire_date, created_at, updated_at
                FROM users WHERE phone = ?
            """, (phone,))
            
            row = cursor.fetchone()
            if row:
                return dict(row)
            return None
    
    @staticmethod
    def get_user_by_id(user_id: int) -> Optional[dict]:
        """通过ID获取用户"""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, phone, name, role, status, expire_date, 
                       created_at, updated_at
                FROM users WHERE id = ?
            """, (user_id,))
            
            row = cursor.fetchone()
            if row:
                return dict(row)
            return None
    
    @staticmethod
    def get_all_users() -> List[dict]:
        """获取所有用户"""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, phone, name, role, status, expire_date, 
                       created_at, updated_at
                FROM users ORDER BY created_at DESC
            """)
            
            return [dict(row) for row in cursor.fetchall()]
    
    @staticmethod
    def update_user(user_id: int, name: str = None, role: str = None,
                   status: str = None, expire_date: str = None) -> bool:
        """更新用户信息"""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            updates = []
            params = []
            
            if name is not None:
                updates.append("name = ?")
                params.append(name)
            if role is not None:
                updates.append("role = ?")
                params.append(role)
            if status is not None:
                updates.append("status = ?")
                params.append(status)
            if expire_date is not None:
                updates.append("expire_date = ?")
                params.append(expire_date)
            
            if not updates:
                return False
            
            updates.append("updated_at = CURRENT_TIMESTAMP")
            params.append(user_id)
            
            cursor.execute(f"""
                UPDATE users SET {', '.join(updates)} WHERE id = ?
            """, params)
            
            conn.commit()
            return cursor.rowcount > 0
    
    @staticmethod
    def update_password(user_id: int, new_password: str) -> bool:
        """更新密码"""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            salt = generate_salt()
            password_hash = hash_password(new_password, salt)
            
            cursor.execute("""
                UPDATE users SET password_hash = ?, salt = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (password_hash, salt, user_id))
            
            conn.commit()
            return cursor.rowcount > 0
    
    @staticmethod
    def delete_user(user_id: int) -> bool:
        """删除用户"""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM users WHERE id = ?", (user_id,))
            conn.commit()
            return cursor.rowcount > 0
    
    @staticmethod
    def verify_password(phone: str, password: str) -> Optional[dict]:
        """验证密码"""
        user = UserModel.get_user_by_phone(phone)
        if not user:
            return None
        
        password_hash = hash_password(password, user["salt"])
        if password_hash == user["password_hash"]:
            return user
        return None
    
    @staticmethod
    def check_user_status(user: dict) -> tuple[bool, str]:
        """检查用户状态"""
        # 检查是否禁用
        if user["status"] == "disabled":
            return False, "账号已被禁用"
        
        # 检查是否过期
        if user["expire_date"]:
            expire_date = datetime.strptime(user["expire_date"], "%Y-%m-%d")
            if datetime.now() > expire_date:
                return False, "账号已过期"
        
        return True, "正常"

# 初始化数据库
init_database()
