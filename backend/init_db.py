"""
数据库初始化脚本
首次部署或重置数据库时运行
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
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {config.MYSQL_DATABASE} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        cursor.execute(f"USE {config.MYSQL_DATABASE}")
        
        # ============ 1. 创建景点表 ============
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
        
        # ============ 2. 创建用户表 ============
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
        
        # ============ 3. 创建评论表 ============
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
        
        # ============ 4. 创建路线表 ============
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
        
        # ============ 5. 创建美食表 ============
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
        
        print("✅ 所有数据库表创建成功")
        
        # ============ 6. 插入景点数据（仅首次） ============
        cursor.execute("SELECT COUNT(*) as count FROM spots")
        result = cursor.fetchone()
        if result[0] == 0:
            # 插入全部75个景点（完整数据参见备份脚本）
            # 这里只插入基础5条，完整数据通过单独脚本导入
            cursor.execute("""
                INSERT INTO spots (name, city, description, image_url, tags, buy_url, heat_score, address, opening_hours) VALUES
                ('故宫', '北京', '明清两代皇家宫殿，世界文化遗产', 'https://picsum.photos/id/104/800/400', '历史建筑,文化,皇家', 'https://gugong.ktria.cn/', 1000, '北京市东城区景山前街4号', '08:30-17:00（周一闭馆）'),
                ('颐和园', '北京', '皇家园林博物馆，避暑胜地', 'https://picsum.photos/id/137/800/400', '园林,避暑,皇家', 'https://www.summerpalace-china.com/', 800, '北京市海淀区新建宫门路19号', '06:30-18:00（旺季）/ 07:00-17:00（淡季）'),
                ('庐山', '江西九江', '避暑胜地，夏季平均气温22°C', 'https://picsum.photos/id/51/800/400', '爬山,避暑,自然', 'https://www.china-lushan.com/', 600, '江西省九江市庐山市牯岭镇', '全天开放（部分景点06:00-18:00）'),
                ('西湖', '杭州', '人间天堂，十景闻名', 'https://picsum.photos/id/96/800/400', '湖泊,园林,文化', 'https://www.hzxh.gov.cn/', 900, '浙江省杭州市西湖区龙井路1号', '全天开放（游船08:00-17:00）'),
                ('长城（八达岭）', '北京', '世界七大奇迹之一，雄伟壮观', 'https://picsum.photos/id/135/800/400', '历史建筑,爬山,文化', 'https://www.badaling.cn/', 1200, '北京市延庆区G6京藏高速58号出口', '06:30-19:00（旺季）/ 07:30-18:00（淡季）')
            """)
            print("✅ 已插入5条基础景点数据")
        else:
            print(f"⏭️ 景点表已有数据，跳过插入（共{result[0]}条）")
        
        conn.commit()
        print("✅ 数据库初始化成功！")
        print("")
        print("=" * 50)
        print("📌 如需导入完整景点/路线/美食/评论数据，请运行:")
        print("   python seed_data.py")
        print("=" * 50)
        
    finally:
        cursor.close()
        conn.close()

if __name__ == "__main__":
    init_database()