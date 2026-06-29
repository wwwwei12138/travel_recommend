"""
为每个景点插入随机评论数据
"""
import pymysql
import random

conn = pymysql.connect(
    host='localhost', port=3306, user='root', password='123456',
    database='travel_recommend', charset='utf8mb4'
)
cursor = conn.cursor()

# 评论表结构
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
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
""")
print("✅ 评论表已创建")

# 清空
cursor.execute("SELECT COUNT(*) FROM comments")
if cursor.fetchone()[0] > 0:
    cursor.execute("TRUNCATE TABLE comments")

cursor.execute("SELECT id, name FROM spots ORDER BY id")
spots = cursor.fetchall()

comment_templates = {
    "all": [
        ("旅行达人", "非常棒的景点，景色优美，值得一去！", 5, 12),
        ("摄影爱好者", "拍照圣地！每一个角落都是风景。", 5, 20),
        ("背包客小王", "性价比很高，推荐大家来玩", 4, 6),
        ("周末出游", "周末带家人来的，整体体验不错", 4, 8),
        ("旅游博主", "网红打卡地，人很多但确实值得", 4, 15),
        ("学生党小张", "学生票很便宜，风景超乎想象", 5, 9),
        ("自由行者", "自由行来的，交通便利，景色宜人", 4, 5),
        ("美食猎人", "附近有很多好吃的，玩得很开心", 4, 7),
        ("亲子游妈妈", "带孩子来的，孩子玩得非常开心", 5, 11),
        ("情侣出游", "和对象一起来的，氛围很好很浪漫", 5, 14),
        ("户外爱好者", "徒步路线很棒，空气清新", 5, 10),
        ("历史文化迷", "历史文化底蕴深厚，讲解员很专业", 5, 13),
        ("自驾游老王", "自驾很方便，停车场够大", 4, 4),
        ("闺蜜同行", "和闺蜜一起来的，拍照超级出片", 5, 18),
        ("独自旅行", "一个人来散心，环境让人心情愉悦", 5, 6),
    ],
    "historical": [
        ("历史老师", "作为历史爱好者，这里让我流连忘返", 5, 16),
        ("古建筑迷", "古建筑保存完好，令人叹为观止", 5, 22),
        ("研学游学生", "学校组织研学来的，学到了很多知识", 4, 5),
    ],
    "nature": [
        ("自然爱好者", "自然风光美不胜收，下次还要来", 5, 17),
        ("登山达人", "爬完全程很有成就感，风景绝了", 5, 19),
        ("生态摄影师", "生态环境很好，拍到了很多珍稀鸟类", 5, 9),
    ],
    "city": [
        ("都市潮人", "城市地标，不来等于白来了", 4, 8),
        ("购物达人", "附近商圈很繁华，逛吃逛吃一整天", 4, 6),
    ],
}

total_comments = 0
for spot_id, spot_name in spots:
    num_comments = random.randint(5, 8)
    templates = list(comment_templates["all"])
    if any(kw in spot_name for kw in ["故宫","长城","天坛","兵马俑","古城","寺","祠","陵","楼","塔","庙","宫","馆","园"]):
        templates.extend(comment_templates["historical"])
    if any(kw in spot_name for kw in ["山","湖","海","岛","瀑布","森林","湿地","自然"]):
        templates.extend(comment_templates["nature"])
    if any(kw in spot_name for kw in ["步行街","商业","广场","中心"]):
        templates.extend(comment_templates["city"])
    selected = random.sample(templates, min(num_comments, len(templates)))
    months = ["04", "05", "06"]
    days = [f"{d:02d}" for d in range(1, 29)]
    for username, content, rating, likes in selected:
        month = random.choice(months)
        day = random.choice(days)
        date_str = f"2025-{month}-{day} {random.randint(8,20):02d}:{random.randint(0,59):02d}"
        reply = f"感谢您的评价，欢迎再来{spot_name}游玩！" if random.random() < 0.3 else None
        avatar_id = random.randint(1, 99)
        avatar = f"https://picsum.photos/id/{avatar_id}/40/40"
        cursor.execute(
            "INSERT INTO comments (spot_id, username, avatar, rating, content, likes, reply, created_at) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
            (spot_id, username, avatar, rating, content, likes, reply, date_str)
        )
        total_comments += 1
    print(f"✅ '{spot_name}'(ID={spot_id}): {num_comments}条评论")

conn.commit()
cursor.close()
conn.close()
print(f"\n🎉 共插入 {total_comments} 条评论数据")