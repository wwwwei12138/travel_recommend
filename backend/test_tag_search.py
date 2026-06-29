import pymysql
from app.config import config

conn = pymysql.connect(
    host=config.MYSQL_HOST, port=config.MYSQL_PORT,
    user=config.MYSQL_USER, password=config.MYSQL_PASSWORD,
    database=config.MYSQL_DATABASE, charset='utf8mb4'
)
cursor = conn.cursor()

# 查看所有景点的标签
cursor.execute("SELECT id, name, tags, description FROM spots ORDER BY id")
all_spots = cursor.fetchall()
print("=== 所有景点标签 ===")
for s in all_spots:
    print(f"  {s[1]}: {s[2]}")

# 检查 user query "想去海边" 的关键词匹配
query_words = ['海边', '度假', '海滩', '游泳', '避暑', '三亚', '沙滩']
print("\n=== 关键词匹配检查 ===")
for s in all_spots:
    matched = []
    for kw in query_words:
        if kw in (s[2] or ''):
            matched.append(kw)
    if matched:
        print(f"  {s[1]} (id={s[0]}) 标签匹配: {matched}")

cursor.close()
conn.close()