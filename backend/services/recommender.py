import logging
import sys
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from nlp.intent_extractor import extract_intent  # noqa: E402
from nlp.sentiment_analyzer import analyze_sentiment  # noqa: E402
from nlp.text_matcher import analyze_query  # noqa: E402
from nlp.utils import extract_keywords_from_text, tokenize  # noqa: E402

try:
    from services.spot_service import load_spots
except ImportError:  # pragma: no cover
    from backend.services.spot_service import load_spots


logger = logging.getLogger(__name__)

DEFAULT_TOP_N = 5
MIN_MATCH_SCORE = 0.08

INTENT_ALIASES = {
    "audience": "family",
    "season": "climate",
    "activity": "route",
}

EXTRA_INTENT_RULES = {
    "food": ["美食", "小吃", "餐厅", "吃饭", "特色菜", "夜市"],
    "family": ["亲子", "孩子", "儿童", "家庭", "老人", "带娃"],
    "route": ["路线", "轻松", "省力", "步行", "徒步", "自驾", "地铁", "交通"],
    "price": ["免费", "便宜", "门票", "价格", "预算", "性价比"],
    "local": ["周边", "附近", "本地", "同城", "市内"],
}

PREFER_WORDS = [
    "人少",
    "凉快",
    "清静",
    "安静",
    "免费",
    "小众",
    "亲子",
    "拍照",
    "历史",
    "文化",
    "自然",
    "轻松",
]

AVOID_WORDS = [
    "人太多",
    "拥挤",
    "排队",
    "太贵",
    "太累",
    "商业化",
    "嘈杂",
]


def _safe_top_n(top_n: int) -> int:
    try:
        return max(1, min(int(top_n or DEFAULT_TOP_N), 50))
    except (TypeError, ValueError):
        return DEFAULT_TOP_N


def _snow_sentiment(query: str) -> str:
    try:
        from snownlp import SnowNLP

        score = SnowNLP(query).sentiments
        if score >= 0.6:
            return "positive"
        if score <= 0.4:
            return "negative"
        return "neutral"
    except Exception:
        result = analyze_sentiment(query)
        return result.get("sentiment", "neutral")


def _canonical_intents(intent_scores: Dict[str, float], query: str) -> List[str]:
    ranked = sorted(intent_scores.items(), key=lambda item: item[1], reverse=True)
    intents = [INTENT_ALIASES.get(intent, intent) for intent, _ in ranked]

    for intent, words in EXTRA_INTENT_RULES.items():
        if any(word in query for word in words):
            intents.append(intent)

    return list(dict.fromkeys(intents))


def build_nlp_analysis(query: str) -> Dict[str, Any]:
    query_info = analyze_query(query) or {}
    keywords = query_info.get("keywords") or extract_keywords_from_text(query, top_n=10)
    intent_scores = query_info.get("intents") or extract_intent(query)

    return {
        "keywords": list(dict.fromkeys(keywords)),
        "intent": _canonical_intents(intent_scores, query),
        "intent_scores": intent_scores,
        "sentiment": _snow_sentiment(query),
        "constraints": {
            "prefer": [word for word in PREFER_WORDS if word in query],
            "avoid": [word for word in AVOID_WORDS if word in query],
        },
    }


def _spot_text(spot: Dict[str, Any]) -> str:
    parts = [
        spot.get("name", ""),
        spot.get("city", ""),
        spot.get("description", ""),
        spot.get("intro", ""),
        spot.get("address", ""),
        " ".join(spot.get("tags") or []),
    ]
    return " ".join(str(part) for part in parts if part)


def _tfidf_scores(query: str, documents: Sequence[str]) -> List[float]:
    if not documents:
        return []
    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity

        vectorizer = TfidfVectorizer(
            tokenizer=tokenize,
            token_pattern=None,
            lowercase=False,
        )
        matrix = vectorizer.fit_transform([query, *documents])
        scores = cosine_similarity(matrix[0:1], matrix[1:]).flatten()
        return [float(score) for score in scores]
    except Exception as exc:
        logger.warning("tf-idf similarity failed, fallback to token overlap: %s", exc)
        query_tokens = set(tokenize(query))
        if not query_tokens:
            return [0.0 for _ in documents]
        scores = []
        for doc in documents:
            doc_tokens = set(tokenize(doc))
            scores.append(len(query_tokens & doc_tokens) / len(query_tokens))
        return scores


def _keyword_score(
    keywords: Sequence[str],
    document: str,
) -> Tuple[float, List[str]]:
    if not keywords:
        return 0.0, []

    doc_tokens = set(tokenize(document))
    matched = []
    for keyword in keywords:
        if keyword in document:
            matched.append(keyword)
            continue
        keyword_tokens = set(tokenize(keyword))
        if keyword_tokens and keyword_tokens & doc_tokens:
            matched.append(keyword)

    unique = list(dict.fromkeys(matched))
    return len(unique) / len(keywords), unique


def _intent_score(query_intents: Sequence[str], document: str) -> float:
    if not query_intents:
        return 0.0
    spot_intents = _canonical_intents(extract_intent(document), document)
    if not spot_intents:
        return 0.0
    overlap = set(query_intents) & set(spot_intents)
    return len(overlap) / len(set(query_intents))


def _rating_score(spot: Dict[str, Any]) -> float:
    rating = spot.get("rating") or 0
    try:
        return max(0.0, min(float(rating) / 5.0, 1.0))
    except (TypeError, ValueError):
        return 0.0


def _match_reason(
    spot: Dict[str, Any],
    matched_keywords: Sequence[str],
    intent_score: float,
    cosine_score: float,
    is_fallback: bool = False,
) -> str:
    if is_fallback:
        return "当前未命中明确关键词，按评分和热度提供兜底参考。"

    reasons = []
    if matched_keywords:
        reasons.append(f"命中关键词：{'、'.join(matched_keywords[:4])}")
    if intent_score > 0:
        reasons.append("与需求意图相符")
    if cosine_score >= 0.2:
        reasons.append("文本描述相似度较高")
    if spot.get("rating"):
        reasons.append(f"评分 {spot.get('rating')}")
    return "；".join(reasons) if reasons else "综合文本相似度和景点评分排序。"


def _recommendation_card(
    spot: Dict[str, Any],
    score: float,
    matched_keywords: Sequence[str],
    match_reason: str,
) -> Dict[str, Any]:
    return {
        "id": spot.get("id"),
        "name": spot.get("name", ""),
        "image_url": spot.get("image_url", ""),
        "description": spot.get("description") or spot.get("intro", ""),
        "tags": spot.get("tags") or [],
        "rating": spot.get("rating", 0),
        "reviews": spot.get("reviews", 0),
        "price": spot.get("price", 0),
        "score": round(score, 4),
        "matched_keywords": list(matched_keywords),
        "match_reason": match_reason,
        "buy_url": spot.get("buy_url", ""),
    }


def recommend_by_text(query: str, top_n: int = DEFAULT_TOP_N) -> Dict[str, Any]:
    query = (query or "").strip()
    top_n = _safe_top_n(top_n)

    if not query:
        return {
            "query": query,
            "nlp_analysis": build_nlp_analysis(""),
            "recommendations": [],
            "results": [],
            "total": 0,
            "message": "查询内容不能为空",
            "data_source": "none",
        }

    nlp_analysis = build_nlp_analysis(query)
    spots, source = load_spots()
    if not spots:
        return {
            "query": query,
            "nlp_analysis": nlp_analysis,
            "recommendations": [],
            "results": [],
            "total": 0,
            "message": "景点数据为空，暂时无法生成推荐列表",
            "data_source": source,
        }

    documents = [_spot_text(spot) for spot in spots]
    cosine_scores = _tfidf_scores(query, documents)
    candidates = []
    for spot, document, cosine_score in zip(spots, documents, cosine_scores):
        keyword_score, matched_keywords = _keyword_score(
            nlp_analysis["keywords"],
            document,
        )
        intent_score = _intent_score(nlp_analysis["intent"], document)
        rating_score = _rating_score(spot)
        score = (
            0.45 * cosine_score
            + 0.30 * keyword_score
            + 0.15 * intent_score
            + 0.10 * rating_score
        )
        candidates.append(
            {
                "spot": spot,
                "score": score,
                "matched_keywords": matched_keywords,
                "intent_score": intent_score,
                "cosine_score": cosine_score,
            }
        )

    matched = [item for item in candidates if item["score"] >= MIN_MATCH_SCORE]
    fallback = False
    if not matched and not nlp_analysis["keywords"] and not nlp_analysis["intent"]:
        matched = sorted(candidates, key=lambda item: _rating_score(item["spot"]), reverse=True)
        fallback = True

    matched.sort(key=lambda item: item["score"], reverse=True)
    recommendations = [
        _recommendation_card(
            item["spot"],
            item["score"],
            item["matched_keywords"],
            _match_reason(
                item["spot"],
                item["matched_keywords"],
                item["intent_score"],
                item["cosine_score"],
                is_fallback=fallback,
            ),
        )
        for item in matched[:top_n]
    ]

    message = "success" if recommendations else "暂无匹配结果，可尝试更换关键词"
    return {
        "query": query,
        "nlp_analysis": nlp_analysis,
        "recommendations": recommendations,
        "results": recommendations,
        "total": len(recommendations),
        "message": message,
        "data_source": source,
    }
