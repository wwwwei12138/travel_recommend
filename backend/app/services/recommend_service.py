import asyncio
import logging
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import jieba
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from snownlp import SnowNLP

from app.database import db
from app.services.baidu_api import map_landmark_name, recognize_landmark


PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from nlp.intent_extractor import extract_intent  # noqa: E402
from nlp.sentiment_analyzer import analyze_sentiment  # noqa: E402
from nlp.text_matcher import analyze_query  # noqa: E402
from nlp.utils import extract_keywords_from_text, tokenize  # noqa: E402


logger = logging.getLogger(__name__)

DEFAULT_TOP_N = 5
MIN_MATCH_SCORE = 0.08

_tfidf_vectorizer = None
_tfidf_matrix = None
_spots_data: List[Dict[str, Any]] = []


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


def _normalize_tags(value: Any) -> List[str]:
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if not value:
        return []
    return [item.strip() for item in str(value).replace("，", ",").replace("、", ",").split(",") if item.strip()]


def _to_float(value: Any, default: float = 0.0) -> float:
    try:
        if value in (None, ""):
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def _normalize_spot(raw: Dict[str, Any]) -> Dict[str, Any]:
    description = raw.get("description") or raw.get("intro") or ""
    return {
        "id": raw.get("id"),
        "name": str(raw.get("name") or "").strip(),
        "city": str(raw.get("city") or "").strip(),
        "image_url": str(raw.get("image_url") or raw.get("imageUrl") or "").strip(),
        "description": str(description or "").strip(),
        "intro": str(raw.get("intro") or description or "").strip(),
        "tags": _normalize_tags(raw.get("tags")),
        "rating": _to_float(raw.get("rating")),
        "reviews": int(_to_float(raw.get("reviews"), 0)),
        "price": _to_float(raw.get("price")),
        "address": str(raw.get("address") or "").strip(),
        "opening_hours": str(raw.get("opening_hours") or raw.get("openingHours") or "").strip(),
        "buy_url": str(raw.get("buy_url") or raw.get("buyUrl") or "").strip(),
    }


def _load_spots_from_database() -> List[Dict[str, Any]]:
    try:
        cursor = db.mysql.cursor()
        cursor.execute(
            """
            SELECT id, name, description, tags, image_url, buy_url
            FROM spots
            """
        )
        rows = cursor.fetchall()
        cursor.close()
        return [_normalize_spot(row) for row in rows if row.get("id") is not None and row.get("name")]
    except Exception as exc:
        logger.warning("load spots from database failed: %s", exc)
        return []


def init_tfidf() -> bool:
    """初始化 TF-IDF 模型；数据库不可用时不阻断应用启动。"""
    global _tfidf_vectorizer, _tfidf_matrix, _spots_data

    _spots_data = _load_spots_from_database()
    if not _spots_data:
        _tfidf_vectorizer = None
        _tfidf_matrix = None
        print("⚠️ 未找到景点数据，文本推荐将返回空候选")
        return False

    documents = [_spot_text(spot) for spot in _spots_data]
    _tfidf_vectorizer = TfidfVectorizer(
        tokenizer=tokenize,
        token_pattern=None,
        lowercase=False,
    )
    _tfidf_matrix = _tfidf_vectorizer.fit_transform(documents)
    print(f"✅ TF-IDF模型初始化完成，共 {len(_spots_data)} 个景点")
    return True


def _ensure_spots_loaded() -> Tuple[List[Dict[str, Any]], str]:
    if _spots_data:
        return _spots_data, "database"
    init_tfidf()
    return _spots_data, "database" if _spots_data else "empty"


def _snow_sentiment(query: str) -> str:
    try:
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
    ranked = sorted((intent_scores or {}).items(), key=lambda item: item[1], reverse=True)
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


def _keyword_score(keywords: Sequence[str], document: str) -> Tuple[float, List[str]]:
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
    return max(0.0, min(_to_float(spot.get("rating")) / 5.0, 1.0))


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


def get_hot_spots(top_n: int = 5) -> List[Dict[str, Any]]:
    spots, _ = _ensure_spots_loaded()
    hot = sorted(spots, key=lambda item: (_rating_score(item), item.get("reviews", 0)), reverse=True)
    return [
        {
            "id": spot.get("id"),
            "name": spot.get("name", ""),
            "image_url": spot.get("image_url") or "https://picsum.photos/300/200",
            "description": spot.get("description") or "暂无描述",
            "tags": spot.get("tags") or [],
            "rating": spot.get("rating", 0),
            "price": spot.get("price", 0),
            "score": round(_rating_score(spot), 4),
            "matched_keywords": [],
            "match_reason": "热门景点推荐",
            "buy_url": spot.get("buy_url") or f"https://example.com/ticket/{spot.get('id')}",
        }
        for spot in hot[:_safe_top_n(top_n)]
    ]


async def recommend_by_text(query: str, top_n: int = DEFAULT_TOP_N) -> Dict[str, Any]:
    query = (query or "").strip()
    top_n = _safe_top_n(top_n)

    if not query:
        return {
            "query": query,
            "nlp_analysis": build_nlp_analysis(""),
            "extracted_keywords": [],
            "sentiment": "neutral",
            "recommendations": [],
            "results": [],
            "total": 0,
            "message": "查询内容不能为空",
            "data_source": "none",
        }

    nlp_analysis = build_nlp_analysis(query)
    spots, source = _ensure_spots_loaded()
    if not spots:
        return {
            "query": query,
            "nlp_analysis": nlp_analysis,
            "extracted_keywords": nlp_analysis.get("keywords", [])[:5],
            "sentiment": nlp_analysis.get("sentiment", "neutral"),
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
        keyword_score, matched_keywords = _keyword_score(nlp_analysis["keywords"], document)
        intent_score = _intent_score(nlp_analysis["intent"], document)
        rating_score = _rating_score(spot)
        score = 0.45 * cosine_score + 0.30 * keyword_score + 0.15 * intent_score + 0.10 * rating_score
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
        "extracted_keywords": nlp_analysis.get("keywords", [])[:5],
        "sentiment": nlp_analysis.get("sentiment", "neutral"),
        "recommendations": recommendations,
        "results": recommendations,
        "total": len(recommendations),
        "message": message,
        "data_source": source,
    }


async def get_similar_spots_by_tags(source_spot: dict, top_n: int = 5):
    spots, _ = _ensure_spots_loaded()
    if not spots:
        return []

    source_tags = " ".join(source_spot.get("tags") or [])
    source_id = source_spot["id"]
    documents = [_spot_text(spot) for spot in spots]
    similarities = _tfidf_scores(source_tags, documents)

    results = []
    for spot, sim in zip(spots, similarities):
        if spot["id"] != source_id and sim > 0.05:
            results.append((spot, sim))

    results.sort(key=lambda item: item[1], reverse=True)
    return [
        _recommendation_card(
            spot,
            sim,
            [],
            f"与{source_spot['name']}风格相似，您可能也喜欢",
        )
        for spot, sim in results[:_safe_top_n(top_n)]
    ]


async def recommend_by_image(image_bytes: bytes, top_n: int = 5):
    spots, _ = _ensure_spots_loaded()
    top_n = _safe_top_n(top_n)

    if not spots:
        return {
            "recognized_spot": None,
            "confidence": 0,
            "recommendations": [],
        }

    loop = asyncio.get_event_loop()
    recognition = await loop.run_in_executor(None, recognize_landmark, image_bytes)

    if recognition is None or recognition.get("name") is None:
        return {
            "recognized_spot": None,
            "confidence": 0,
            "recommendations": get_hot_spots(top_n),
        }

    recognized_name = map_landmark_name(recognition["name"])
    confidence = recognition.get("score", 0.5)
    matched_spot = next((spot for spot in spots if spot["name"] == recognized_name), None)

    if matched_spot is None:
        return {
            "recognized_spot": recognized_name,
            "confidence": confidence,
            "recommendations": get_hot_spots(top_n),
        }

    recommendations = [
        _recommendation_card(
            matched_spot,
            1.0,
            [recognized_name],
            f"您上传的图片正是{matched_spot['name']}",
        )
    ]

    similar_spots = await get_similar_spots_by_tags(matched_spot, top_n + 1)
    for spot in similar_spots:
        if spot["id"] != matched_spot["id"] and len(recommendations) < top_n:
            recommendations.append(spot)

    if len(recommendations) < top_n:
        recommendations.extend(get_hot_spots(top_n - len(recommendations)))

    return {
        "recognized_spot": recognized_name,
        "confidence": confidence,
        "recommendations": recommendations[:top_n],
    }
