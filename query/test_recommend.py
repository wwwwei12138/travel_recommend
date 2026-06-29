"""测试文本推荐匹配效果"""
import requests
import json

TESTS = [
    "一家三口去玩",
    "情侣去哪里好",
    "想去海边散散心",
    "北京有什么好玩的",
    "自然风光",
    "历史文化景点",
]

for query in TESTS:
    print(f"\n{'='*50}")
    print(f"查询: {query}")
    print('='*50)
    try:
        r = requests.post(
            "http://127.0.0.1:8000/api/v1/recommend/by-text",
            json={"query": query, "top_n": 5},
            timeout=30,
        )
        data = r.json()
        items = data.get("data", {}).get("results", [])
        if items:
            for item in items:
                name = item.get("name", "")
                score = item.get("match_score", 0)
                reason = item.get("match_reason", "")
                print(f"  {name:10} {score*100:4.0f}%  {reason}")
        else:
            print("  (无结果)")
    except Exception as e:
        print(f"  Error: {e}")