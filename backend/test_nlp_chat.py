"""
测试 NLP 集成效果：验证旅游相关问题/普通问题的分类和增强提示词构建
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from nlp.text_matcher import analyze_query


def _check_is_tourism_related(nlp_result: dict) -> bool:
    """
    判断用户问题是否与旅游相关
    """
    intents = nlp_result.get("intents") or {}
    keywords = nlp_result.get("keywords") or []
    main_intent_name = nlp_result.get("main_intent_name", "")

    # === 1. 关键词中包含明确的旅游相关词汇 ===
    tourism_keywords = {"景点", "旅游", "旅行", "游玩", "景区", "推荐景点", "适合"}
    for kw in keywords:
        if kw in tourism_keywords:
            return True

    # === 2. 非旅游的通用意图标记 ===
    # 这些意图组合通常不是旅游相关
    non_tourism_intent_markers = {
        # 只有climate且得分较低（纯天气询问）
        frozenset({"climate"}): lambda i: i.get("climate", 0) <= 0.5,
    }

    if intents:
        intent_keys = frozenset(intents.keys())
        for marker, checker in non_tourism_intent_markers.items():
            if marker.issubset(intent_keys) and checker(intents):
                return False

    # === 3. 有明确的高分意图命中 ===
    if intents:
        max_score = max(intents.values())
        # 主要意图名称表明是旅游相关
        tourism_intent_names = {"风景", "文化", "活动", "人群", "季节", "人流"}
        if main_intent_name in tourism_intent_names and max_score >= 1.0:
            return True
        # 有多个意图命中且分数较高
        if len(intents) >= 2:
            tourism_intents = {k for k in intents if k not in {"climate"}}
            if len(tourism_intents) >= 2 and max_score >= 0.5:
                return True
            # 单意图排除climate
            if len(tourism_intents) >= 1 and max_score >= 1.0 and "climate" not in tourism_intents:
                return True

    return False


def test_nlp_analysis():
    test_cases = [
        ("推荐适合拍照的景点", "旅游相关"),
        ("今天天气怎么样", "非旅游"),
        ("杭州有什么适合带孩子去玩的地方", "旅游相关"),
        ("帮我推荐几个北京景点", "旅游相关"),
        ("写一首关于春天的诗", "非旅游"),
        ("故宫门票多少钱", "旅游相关"),
        ("什么是人工智能", "非旅游"),
        ("西湖有什么好玩的", "旅游相关"),
    ]

    print("=" * 70)
    print(f"{'测试问题':40s} {'预期':10s} {'判定':10s} {'结果':10s}")
    print("=" * 70)

    for query, expected in test_cases:
        r = analyze_query(query)
        intents = r.get("intents") or {}
        keywords = r.get("keywords") or []
        is_tourism = _check_is_tourism_related(r)
        result = "✅" if (is_tourism and expected == "旅游相关") or (not is_tourism and expected == "非旅游") else "❌"
        status = "旅游" if is_tourism else "非旅游"
        print(f"{query:40s} {expected:10s} {status:10s} {result:10s}")
        print(f"{'':40s} 意图={intents}")
        print(f"{'':40s} 关键词={keywords}")
        print()


if __name__ == "__main__":
    test_nlp_analysis()