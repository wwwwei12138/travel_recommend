"""
数据库初始化入口
用法：
  1. 直接运行: python init_db.py
  2. 通过 Docker: docker exec travel_mysql mysql ... < init.sql
"""
import pymysql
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

        # 创建所有表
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
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INT PRIMARY KEY AUTO_INCREMENT,
                username VARCHAR(50) NOT NULL UNIQUE,
                password VARCHAR(64) NOT NULL,
                nickname VARCHAR(50),
                email VARCHAR(100),
                avatar VARCHAR(500) DEFAULT '',
                bio VARCHAR(200) DEFAULT '',
                gender VARCHAR(10) DEFAULT '',
                phone VARCHAR(20) DEFAULT '',
                level INT DEFAULT 1,
                bg_image VARCHAR(500) DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)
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
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS search_history (
                id INT AUTO_INCREMENT PRIMARY KEY,
                keyword VARCHAR(255) NOT NULL,
                searched_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_keyword (keyword),
                INDEX idx_searched_at (searched_at)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)
        print("✅ 所有数据表创建成功")
        print("")
        print("=" * 60)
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