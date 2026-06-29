"""
数据库初始化入口
用法：
  1. 直接运行: python init_db.py
  2. 通过 Docker: docker exec travel_mysql mysql ... < init.sql
"""
import pymysql
import hashlib
from app.config import config


def init_database():
    conn = pymysql.connect(
        host=config.MYSQL_HOST,
        port=config.MYSQL_PORT,
        user=config.MYSQL_USER,
        password=config.MYSQL_PASSWORD,
        charset='utf8mb4'
    )
    try:
        cursor = conn.cursor()
        cursor.execute(
            f"CREATE DATABASE IF NOT EXISTS {config.MYSQL_DATABASE} "
            f"CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
        )
        print("✅ 数据库创建/已存在")

        cursor.execute(f"USE {config.MYSQL_DATABASE}")

        # 创建景点表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS spots (
                id INT PRIMARY KEY AUTO_INCREMENT,
                name VARCHAR(100) NOT NULL,
                city VARCHAR(50) DEFAULT '',
                description TEXT,
                image_url VARCHAR(500) DEFAULT '',
                tags VARCHAR(200) DEFAULT '',
                buy_url VARCHAR(500) DEFAULT '',
                heat_score INT DEFAULT 500,
                address VARCHAR(200) DEFAULT '',
                opening_hours VARCHAR(200) DEFAULT '',
                status INT DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)

        # 创建用户表（含管理员角色和状态）
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INT PRIMARY KEY AUTO_INCREMENT,
                username VARCHAR(50) NOT NULL UNIQUE,
                password VARCHAR(64) NOT NULL,
                nickname VARCHAR(50),
                email VARCHAR(100),
                avatar_url VARCHAR(500) DEFAULT '',
                avatar VARCHAR(500) DEFAULT '',
                bio VARCHAR(200) DEFAULT '',
                gender VARCHAR(10) DEFAULT '',
                phone VARCHAR(20) DEFAULT '',
                level INT DEFAULT 1,
                role VARCHAR(20) DEFAULT 'user',
                status INT DEFAULT 1,
                bg_image VARCHAR(500) DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)

        # 创建评论表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS comments (
                id INT PRIMARY KEY AUTO_INCREMENT,
                spot_id INT NOT NULL,
                user_id INT DEFAULT NULL,
                username VARCHAR(50) NOT NULL DEFAULT '游客',
                avatar VARCHAR(500) DEFAULT '',
                rating DECIMAL(2,1) NOT NULL DEFAULT 5.0,
                content TEXT NOT NULL,
                likes INT DEFAULT 0,
                reply VARCHAR(500) DEFAULT NULL,
                images TEXT DEFAULT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                parent_id INT DEFAULT NULL,
                FOREIGN KEY (spot_id) REFERENCES spots(id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)

        # 创建路线表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS spot_routes (
                id INT PRIMARY KEY AUTO_INCREMENT,
                spot_id INT NOT NULL,
                title VARCHAR(100) NOT NULL,
                description TEXT,
                duration VARCHAR(50),
                icon VARCHAR(10) DEFAULT '🚶',
                image_url VARCHAR(500) DEFAULT '',
                FOREIGN KEY (spot_id) REFERENCES spots(id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)

        # 创建美食表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS spot_foods (
                id INT PRIMARY KEY AUTO_INCREMENT,
                spot_id INT NOT NULL,
                name VARCHAR(100) NOT NULL,
                price VARCHAR(50),
                description TEXT,
                image_url VARCHAR(500) DEFAULT '',
                FOREIGN KEY (spot_id) REFERENCES spots(id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)

        # 创建搜索历史表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS search_history (
                id INT AUTO_INCREMENT PRIMARY KEY,
                keyword VARCHAR(255) NOT NULL,
                searched_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_keyword (keyword),
                INDEX idx_searched_at (searched_at)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)

        # 创建操作日志表（管理员用）
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS operation_logs (
                id INT AUTO_INCREMENT PRIMARY KEY,
                admin_id INT NOT NULL,
                admin_name VARCHAR(50) NOT NULL,
                action VARCHAR(50) NOT NULL,
                target_type VARCHAR(50) DEFAULT '',
                target_id INT DEFAULT NULL,
                detail TEXT,
                ip_address VARCHAR(50) DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_admin_id (admin_id),
                INDEX idx_action (action),
                INDEX idx_created_at (created_at)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)

        # 检查是否已有管理员账号，如果没有则创建默认管理员
        cursor.execute("SELECT COUNT(*) as cnt FROM users WHERE role='admin'")
        result = cursor.fetchone()
        if result[0] == 0:
            admin_password = hashlib.sha256("admin123".encode()).hexdigest()
            cursor.execute(
                "INSERT INTO users (username, password, nickname, email, role, status) VALUES (%s, %s, %s, %s, %s, %s)",
                ("admin", admin_password, "系统管理员", "admin@travel.com", "admin", 1)
            )
            print("✅ 已创建默认管理员账号 (admin / admin123)")
        else:
            print("✅ 管理员账号已存在")

        conn.commit()
        print("✅ 所有数据表创建成功")
        print("")
        print("=" * 60)
        print("📌 管理员账号信息：")
        print("   账号: admin")
        print("   密码: admin123")
        print("   登录地址: http://localhost:5173/admin/login")
        print("=" * 60)
        print("")
        print("📌 数据导入步骤（按顺序执行）：")
        print("   1. seed_spots.sql          → 插入71个景点数据")
        print("   2. seed_routes_foods_comments.py → 更新地址/开放时间 + 路线 + 美食 + 评论")
        print("=" * 60)
        conn.commit()
    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    init_database()