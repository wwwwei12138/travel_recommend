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
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {config.MYSQL_DATABASE} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        cursor.execute(f"USE {config.MYSQL_DATABASE}")
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS spots (
                id INT PRIMARY KEY AUTO_INCREMENT,
                name VARCHAR(100) NOT NULL,
                city VARCHAR(50),
                description TEXT,
                image_url VARCHAR(500),
                tags VARCHAR(200),
                buy_url VARCHAR(500),
                heat_score INT DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        cursor.execute("SELECT COUNT(*) as count FROM spots")
        result = cursor.fetchone()
        if result[0] == 0:
            cursor.execute("""
                INSERT INTO spots (name, city, description, image_url, tags, buy_url, heat_score) VALUES
                ('故宫', '北京', '明清两代皇家宫殿，世界文化遗产', 'https://example.com/gugong.jpg', '历史建筑,文化,皇家', 'https://example.com/buy/1', 1000),
                ('颐和园', '北京', '皇家园林博物馆，避暑胜地', 'https://example.com/yiheyuan.jpg', '园林,避暑,皇家', 'https://example.com/buy/2', 800),
                ('庐山', '江西九江', '避暑胜地，夏季平均气温22°C', 'https://example.com/lushan.jpg', '爬山,避暑,自然', 'https://example.com/buy/3', 600),
                ('西湖', '杭州', '人间天堂，十景闻名', 'https://example.com/xihu.jpg', '湖泊,园林,文化', 'https://example.com/buy/4', 900),
                ('长城', '北京', '世界七大奇迹之一', 'https://example.com/greatwall.jpg', '历史建筑,爬山,文化', 'https://example.com/buy/5', 1200)
            """)
            print("✅ 已插入5条示例景点数据")
        
        conn.commit()
        print("✅ 数据库初始化成功！")
        
    finally:
        cursor.close()
        conn.close()

if __name__ == "__main__":
    init_database()