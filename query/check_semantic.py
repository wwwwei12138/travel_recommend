import pymysql
conn = pymysql.connect(
    host="172.17.0.4", port=3306, user="root", password="123456",
    database="travel_recommend", charset="utf8mb4",
    cursorclass=pymysql.cursors.DictCursor
)
c = conn.cursor()

# 检查语义标签是否已生成
c.execute("SELECT COUNT(*) as cnt FROM spots WHERE semantic_tags IS NOT NULL AND semantic_tags != ''")
r = c.fetchone()
print(f"已有语义标签的景点: {r['cnt']}")

# 查看示例
if r["cnt"] > 0:
    c.execute("SELECT id, name, semantic_tags FROM spots WHERE semantic_tags IS NOT NULL LIMIT 1")
    r2 = c.fetchone()
    print(f"示例景点: {r2['name']}")
    import json
    tags = json.loads(r2["semantic_tags"])
    print(f"适合场景: {tags.get('scenes', [])}")
    print(f"扩展关键词: {tags.get('keywords_extended', [])}")
else:
    print("还没有语义标签数据")

c.close()
conn.close()