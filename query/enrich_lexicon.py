"""
用DeepSeek重新生成高质量的意图词库
"""
import requests
import json
import time

DEEPSEEK_API_KEY = "sk-3bbd620c986148a9a39fcb38291f9e6e"
DEEPSEEK_URL = "https://api.deepseek.com/v1/chat/completions"

CATEGORIES = {
    "audience": "人群（适合什么人群去）",
    "scenery": "风景（什么类型的风景/景观）",
    "culture": "文化（历史文化特色）",
    "activity": "活动（可以做什么活动）",
    "climate": "气候（天气气温相关）",
    "season": "季节（适合什么季节去）",
    "crowd": "人流（人多/人少相关）"
}

def call_deepseek(cat_id, cat_desc, existing_keywords):
    prompt = f"""你是一个旅游NLP专家。请为"旅游景点意图分类"生成关键词词库。

当前分类: {cat_id}（{cat_desc}）

已有的部分关键词（包括一些评论噪声词，需要清理）：
{json.dumps(list(existing_keywords.keys())[:30], ensure_ascii=False)}

请重新生成一份高质量的{cat_desc}关键词列表要求：
1. 每个词附带权重(0.1-1.0)，核心词1.0，相关词0.6-0.8，弱相关词0.3-0.5
2. 包含用户搜索时可能使用的各种说法（包括口语化表达）
3. 去除噪声词（人名、专有名词等）
4. 共生成40-60个词
5. 只返回JSON格式：{{"word1": 1.0, "word2": 0.8, ...}}"""

    try:
        resp = requests.post(DEEPSEEK_URL,
            headers={"Authorization": f"Bearer {DEEPSEEK_API_KEY}", "Content-Type": "application/json"},
            json={
                "model": "deepseek-chat",
                "messages": [
                    {"role": "system", "content": "你是一个旅游NLP专家，只返回JSON数据。"},
                    {"role": "user", "content": prompt}
                ],
                "max_tokens": 2000,
                "temperature": 0.3
            },
            timeout=60
        )
        if resp.status_code == 200:
            content = resp.json()["choices"][0]["message"]["content"]
            content = content.strip()
            if content.startswith("```json"): content = content[7:]
            if content.startswith("```"): content = content[3:]
            if content.endswith("```"): content = content[:-3]
            return json.loads(content)
    except Exception as e:
        print(f"  Error: {e}")
    return None


# 加载现有词库
with open("nlp/data/intent_lexicon.json", "r", encoding="utf-8") as f:
    lexicon = json.load(f)

for cat_id, cat_desc in CATEGORIES.items():
    print(f"正在处理: {cat_id} ({cat_desc})...")
    old_keywords = lexicon[cat_id]["keywords"]
    
    new_keywords = call_deepseek(cat_id, cat_desc, old_keywords)
    if new_keywords:
        lexicon[cat_id]["keywords"] = new_keywords
        print(f"  ✅ 生成了 {len(new_keywords)} 个新词")
    else:
        print(f"  ❌ 生成失败，保留原有{len(old_keywords)}个词")
    
    time.sleep(2)  # 限流

# 保存
with open("nlp/data/intent_lexicon.json", "w", encoding="utf-8") as f:
    json.dump(lexicon, f, ensure_ascii=False, indent=2)

print("\n✅ 词库更新完成！")