"""
为景点生成丰富的语义标签（使用DeepSeek）
将生成的标签存入 spots 表的 semantic_tags 字段
"""
import pymysql
import requests
import json
import time
import hashlib

DEEPSEEK_API_KEY = "sk-3bbd620c986148a9a39fcb38291f9e6e"
DEEPSEEK_URL = "https://api.deepseek.com/v1/chat/completions"

DB = {
    "host": "127.0.0.1",
    "port": 3307,
    "user": "root",
    "password": "123456",
    "database": "travel_recommend",
    "charset": "utf8mb4",
    "connect_timeout": 5
}

SYSTEM_PROMPT = """你是一个旅游景点分析专家。请分析景点并生成JSON格式的语义标签。
严格按照以下JSON格式返回，不要加任何解释：

{
  "scenes": ["适合的场景，3-5个"],
  "feelings": ["游客的情感体验，2-3个"],
  "activities": ["适合的活动，3-5个"],
  "seasons": ["适合的季节，1-4个"],
  "crowd_types": ["适合的人群类型，2-4个"],
  "landscape_types": ["景观类型，2-4个"],
  "keywords_extended": ["扩展关键词，5-10个用于NLP匹配的词"],
  "short_description": "一句话生动描述（20字以内）"
}"""


def call_deepseek(prompt):
    try:
        resp = requests.post(DEEPSEEK_URL,
            headers={"Authorization": f"Bearer {DEEPSEEK_API_KEY}", "Content-Type": "application/json"},
            json={
                "model": "deepseek-chat",
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt}
                ],
                "max_tokens": 500,
                "temperature": 0.3
            },
            timeout=30
        )
        if resp.status_code == 200:
            r = resp.json()
            content = r["choices"][0]["message"]["content"]
            # 提取JSON
            content = content.strip()
            if content.startswith("```json"):
                content = content[7:]
            if content.startswith("```"):
                content = content[3:]
            if content.endswith("```"):
                content = content[:-3]
            content = content.strip()
            return json.loads(content)
    except:
        pass
    return None


def main():
    conn = pymysql.connect(**DB)
    c = conn.cursor(pymysql.cursors.DictCursor)

    # 确保表有semantic_tags字段
    c.execute("SELECT COUNT(*) as cnt FROM information_schema.COLUMNS "
              "WHERE TABLE_SCHEMA='travel_recommend' AND TABLE_NAME='spots' AND COLUMN_NAME='semantic_tags'")
    if c.fetchone()["cnt"] == 0:
        c.execute("ALTER TABLE spots ADD COLUMN semantic_tags TEXT AFTER tags")
        print("✅ semantic_tags 字段已添加")
        conn.commit()

    # 获取所有景点
    c.execute("SELECT id, name, city, description, tags FROM spots ORDER BY id")
    spots = c.fetchall()
    print(f"📊 共 {len(spots)} 个景点需要处理")

    success = 0
    for i, spot in enumerate(spots):
        spot_id = spot["id"]
        name = spot["name"]
        city = spot["city"]
        desc = spot["description"]
        tags = spot["tags"]

        # 检查是否已有语义标签
        if spot.get("semantic_tags"):
            print(f"  ⏭️ [{i+1}/{len(spots)}] {name} - 已有标签，跳过")
            continue

        prompt = f"""景点名称：{name}
所在城市：{city}
景点描述：{desc}
现有标签：{tags}

请分析这个景点，生成语义标签JSON。"""

        print(f"  🔄 [{i+1}/{len(spots)}] {name}...", end=" ", flush=True)

        result = None
        for retry in range(3):
            result = call_deepseek(prompt)
            if result:
                break
            time.sleep(2)

        if result:
            semantic_json = json.dumps(result, ensure_ascii=False)
            c.execute("UPDATE spots SET semantic_tags=%s WHERE id=%s", (semantic_json, spot_id))
            conn.commit()
            success += 1
            print(f"✅ {result.get('short_description', '')[:30]}")
        else:
            print(f"❌ DeepSeek调用失败")

        time.sleep(1)  # 限流

    print(f"\n🎉 完成！成功处理 {success}/{len(spots)} 个景点")
    c.close()
    conn.close()


if __name__ == "__main__":
    main()