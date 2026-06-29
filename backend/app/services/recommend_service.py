import sys
import os
import glob

# 将项目根目录加入 sys.path，以便导入 nlp 模块
_PROJECT_ROOT = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from app.database import db
from app.services.baidu_api import recognize_landmark, map_landmark_name
import asyncio
import random

# 图片目录配置
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SPOT_IMAGES_DIR = os.path.join(BASE_DIR, "static", "images", "spots")
BASE_IMAGE_URL = "http://localhost:8000/static/images/spots"


def _get_spot_image(name: str) -> str:
    """
    根据景点名称从 spots 目录中查找对应图片
    文件名格式为：{id}_{景点名}.{扩展名}
    """
    if not os.path.exists(SPOT_IMAGES_DIR):
        return f"https://picsum.photos/seed/{name}/400/300"
    
    for ext in ['*.jpg', '*.jpeg', '*.png', '*.webp']:
        pattern = os.path.join(SPOT_IMAGES_DIR, ext)
        for filepath in glob.glob(pattern):
            filename = os.path.basename(filepath)
            parts = filename.rsplit('.', 1)[0].split('_', 1)
            if len(parts) == 2:
                spot_name_in_file = parts[1]
                if name == spot_name_in_file or name.startswith(spot_name_in_file) or spot_name_in_file.startswith(name):
                    return f"{BASE_IMAGE_URL}/{filename}"
    
    return f"https://picsum.photos/seed/{name}/400/300"

# === nlp 模块导入 ===
from nlp.text_matcher import analyze_query as nlp_analyze_query
from nlp.intent_extractor import get_intent_lexicon
from nlp.sentiment_analyzer import analyze_sentiment as nlp_analyze_sentiment

# 全局TF-IDF模型和矩阵
_tfidf_vectorizer = None
_tfidf_matrix = None
_spots_data = None


def init_tfidf():
    """初始化TF-IDF模型（服务启动时调用）"""
    global _tfidf_vectorizer, _tfidf_matrix, _spots_data
    
    cursor = db.mysql.cursor()
    cursor.execute("SELECT id, name, description, tags, image_url, buy_url FROM spots")
    _spots_data = cursor.fetchall()
    cursor.close()
    
    if not _spots_data:
        print("⚠️ 未找到景点数据，请先初始化数据库")
        return
    
    # 构建文档：景点名称 + 描述 + 标签
    documents = []
    for spot in _spots_data:
        text = f"{spot['name']} {spot['description'] or ''} {spot['tags'] or ''}"
        documents.append(text)
    
    _tfidf_vectorizer = TfidfVectorizer(token_pattern=r"(?u)\b\w+\b", stop_words=None)
    _tfidf_matrix = _tfidf_vectorizer.fit_transform(documents)
    print(f"✅ TF-IDF模型初始化完成，共 {len(_spots_data)} 个景点")


def get_hot_spots(top_n: int = 5):
    """获取热门景点（冷启动兜底）"""
    cursor = db.mysql.cursor()
    cursor.execute(
        "SELECT id, name, image_url, description, tags, buy_url FROM spots ORDER BY heat_score DESC LIMIT %s",
        (top_n,)
    )
    spots = cursor.fetchall()
    cursor.close()
    
    return [
        {
            "id": spot['id'],
            "name": spot['name'],
            "imageUrl": _get_spot_image(spot['name']),
            "intro": spot['description'] or "暂无描述",
            "tags": [t.strip() for t in (spot.get('tags', '') or '').split(',') if t.strip()][:3],
            "rating": 4.5,
            "price": 0,
            "reviews": 0,
            "match_reason": "热门景点推荐",
        }
        for spot in spots
    ]


def get_random_spots(top_n: int = 5):
    """获取随机热门景点（每次不同）"""
    cursor = db.mysql.cursor()
    cursor.execute("SELECT id, name, image_url, description, tags, buy_url FROM spots ORDER BY RAND() LIMIT %s", (top_n,))
    spots = cursor.fetchall()
    cursor.close()
    
    return [
        {
            "id": spot['id'],
            "name": spot['name'],
            "imageUrl": _get_spot_image(spot['name']),
            "intro": spot['description'] or "暂无描述",
            "tags": [t.strip() for t in (spot.get('tags', '') or '').split(',') if t.strip()][:3],
            "rating": 4.5,
            "price": 0,
            "reviews": 0,
            "match_reason": "随机推荐",
        }
        for spot in spots
    ]


def generate_match_reason(query_analysis, spot, similarity):
    """
    使用 nlp 意图分析生成更丰富的匹配理由
    """
    main_intent = query_analysis.get('main_intent_name', '')
    keywords = query_analysis.get('keywords', [])
    spot_tags = spot.get('tags', '')
    spot_name = spot.get('name', '')

    reasons = []

    # 1. 意图匹配：如果用户查询有明确的意图，且景点标签命中
    if main_intent and main_intent != '通用':
        reasons.append(f"符合您对「{main_intent}」的需求")

    # 2. 标签匹配
    for kw in keywords:
        if kw in spot_tags or kw in spot_name:
            reasons.append(f"匹配'{kw}'")
            break

    # 3. 相似度匹配
    if similarity > 0.3:
        reasons.append(f"文本相似度{int(similarity * 100)}%")

    if reasons:
        return "，".join(reasons)
    return "根据您的描述推荐"


def _build_spot_query_text(spot):
    """构建景点文本用于意图分析"""
    return f"{spot['name']} {spot.get('description', '') or ''} {spot.get('tags', '') or ''}"


async def recommend_by_text(query: str, top_n: int = 5):
    """
    文本推荐核心逻辑（集成 nlp 模块）
    参数: query - 用户输入的文字描述
    返回: 符合接口文档格式的推荐结果
    """
    global _tfidf_vectorizer, _tfidf_matrix, _spots_data

    if _tfidf_vectorizer is None:
        init_tfidf()

    if not _spots_data:
        return {
            "extracted_keywords": [],
            "sentiment": "neutral",
            "recommendations": []
        }

    # ============ 第1步：使用 nlp 模块分析用户查询 ============
    query_analysis = nlp_analyze_query(query)
    keywords = query_analysis.get('keywords', [])
    intents = query_analysis.get('intents', {})
    main_intent = query_analysis.get('main_intent_name', '通用')
    preferred_sentiment = query_analysis.get('preferred_sentiment', 'positive')

    # 如果没有提取到关键词，使用 jieba 兜底
    if not keywords:
        import jieba
        words = jieba.lcut(query)
        stopwords = {'的', '了', '在', '是', '我', '想', '去', '一个', '地方', '有', '和', '与', '或', '就', '都', '也', '还', '要', '会', '可以'}
        keywords = [w for w in words if len(w) > 1 and w not in stopwords]

    # ============ 第2步：使用 nlp 情感分析用户查询 ============
    sentiment_result = nlp_analyze_sentiment(query)
    sentiment = sentiment_result.get('sentiment', 'neutral')

    # ============ 第3步：TF-IDF相似度计算 ============
    query_vec = _tfidf_vectorizer.transform([query])
    similarities = cosine_similarity(query_vec, _tfidf_matrix).flatten()

    # ============ 第4步：综合匹配评分并排序 ============
    scored_spots = []
    intent_lexicon = get_intent_lexicon()

    # 先用意图分类 + 关键词匹配景点（NLP核心）
    main_intents = [cat for cat, score in intents.items() if score > 0]
    keyword_matched_ids = set()
    intent_matched_ids = set()
    
    for idx, spot in enumerate(_spots_data):
        name = spot['name'] or ''
        tags = spot.get('tags', '') or ''
        desc = spot.get('description', '') or ''
        spot_tags_list = [t.strip() for t in tags.split(',') if t.strip()]
        
        # === 方法1：意图分类匹配（核心）===
        # 检查景点标签是否命中用户的意图分类
        # 例如：用户意图=scenery（风景），景点标签="海滩,度假,游泳" → 命中
        for cat in main_intents:
            cat_name = intent_lexicon.get_category_name(cat)  # "风景"/"文化"/"活动"
            # 检查景点标签中是否有该分类的关键词特征
            if cat_name and cat_name in name:
                intent_matched_ids.add(idx)
                continue
            # 检查标签是否包含风景类特征词
            for tag in spot_tags_list:
                if tag in ('山水','海边','湖泊','森林','草原','沙漠','雪山','峡谷','海滩','大海','沙滩'):
                    if cat == 'scenery':
                        intent_matched_ids.add(idx)
                        break
        
        # === 方法2：关键词精确匹配 ===
        for kw in keywords:
            if kw in name or kw in tags or kw in desc:
                keyword_matched_ids.add(idx)
                break
            # 字符级模糊匹配（"海边"→"海" 匹配 "海滩"→"海"）
            for tag in spot_tags_list:
                if not tag:
                    continue
                if len(kw) >= 2:
                    common_chars = set(kw) & set(tag)
                    if len(common_chars) >= 1:
                        keyword_matched_ids.add(idx)
                        break

    for idx, spot in enumerate(_spots_data):
        tfidf_score = similarities[idx]

        is_intent_match = idx in intent_matched_ids
        is_kw_match = idx in keyword_matched_ids
        
        # 意图匹配：加0.5，关键词匹配：加0.3
        intent_bonus = 0.5 if is_intent_match else 0
        keyword_bonus = 0.3 if is_kw_match else 0
        
        # 既无意向又无关键词则跳过
        if tfidf_score <= 0 and not is_intent_match and not is_kw_match:
            continue

        # 对景点文本进行意图分析，计算意图匹配度
        spot_text = _build_spot_query_text(spot)
        spot_intents = intent_lexicon.extract_intent(spot_text)

        # 计算意图匹配得分
        intent_match_score = 0.0
        if intents and spot_intents:
            common_intents = set(intents.keys()) & set(spot_intents.keys())
            if common_intents:
                for cat in common_intents:
                    intent_match_score += min(intents[cat], spot_intents.get(cat, 0))

        # 综合评分 = 0.3*tfidf + 0.25*intent_bonus + 0.2*kw_bonus + 0.25*intent_match
        combined_score = (
            0.3 * tfidf_score + 
            0.25 * min(1.0, intent_bonus) + 
            0.2 * min(1.0, keyword_bonus) + 
            0.25 * min(1.0, intent_match_score)
        )

        scored_spots.append((idx, combined_score, tfidf_score, intent_match_score))

    # 按综合评分排序，关键词匹配的优先
    scored_spots.sort(key=lambda x: (-x[1], -x[2]))
    top_spots = scored_spots[:top_n]

    # ============ 第5步：构建推荐结果 ============
    results = []
    for idx, combined, tfidf_score, intent_score in top_spots:
        spot = _spots_data[idx]

        # 解析标签为数组
        tags_str = spot.get('tags', '') or ''
        tags = [t.strip() for t in tags_str.split(',') if t.strip()]

        match_reason = generate_match_reason(query_analysis, spot, tfidf_score)

        if intent_score > 0.3:
            match_reason = f"与您的偏好高度相关，" + match_reason

        results.append({
            "id": spot['id'],
            "name": spot['name'],
            "imageUrl": _get_spot_image(spot['name']),
            "intro": spot['description'] or "暂无描述",
            "tags": tags[:3],
            "rating": 4.5,
            "price": 0,
            "reviews": 0,
            "match_reason": match_reason,
        })

    # 如果结果不足，补充随机热门景点（避免每次都相同）
    if len(results) < top_n:
        random_spots = get_random_spots(top_n * 2)
        random.shuffle(random_spots)
        results.extend(random_spots[:top_n - len(results)])

    return {
        "results": results,
        "total": len(results),
        "extracted_keywords": keywords[:8],
        "sentiment": sentiment,
        "query_analysis": {
            "main_intent": main_intent,
            "intents": intents,
            "preferred_sentiment": preferred_sentiment,
        },
    }


async def get_similar_spots_by_tags(source_spot: dict, top_n: int = 5):
    """根据标签获取相似景点"""
    global _spots_data, _tfidf_vectorizer, _tfidf_matrix
    
    source_tags = source_spot.get('tags', '')
    source_id = source_spot['id']
    
    # 构建查询文本
    query_text = source_tags
    
    # 使用TF-IDF计算相似度
    query_vec = _tfidf_vectorizer.transform([query_text])
    similarities = cosine_similarity(query_vec, _tfidf_matrix).flatten()
    
    # 获取相似度最高的景点（排除自身）
    results = []
    for idx, sim in enumerate(similarities):
        spot = _spots_data[idx]
        if spot['id'] != source_id and sim > 0.05:
            results.append((idx, sim))
    
    results.sort(key=lambda x: x[1], reverse=True)
    top_indices = [idx for idx, _ in results[:top_n]]
    
    recommendations = []
    for idx in top_indices:
        spot = _spots_data[idx]
        recommendations.append({
            "id": spot['id'],
            "name": spot['name'],
            "image_url": _get_spot_image(spot['name']),
            "description": spot['description'] or "暂无描述",
            "match_reason": f"与{source_spot['name']}风格相似，您可能也喜欢",
            "buy_url": spot['buy_url'] or f"https://example.com/ticket/{spot['id']}"
        })
    
    return recommendations


async def recommend_by_image(image_bytes: bytes, top_n: int = 5):
    """
    图像推荐核心逻辑（调用百度API）
    参数: image_bytes - 图片二进制数据
    返回: 符合接口文档格式的推荐结果
    """
    global _spots_data, _tfidf_vectorizer, _tfidf_matrix
    
    if _spots_data is None:
        init_tfidf()
    
    if not _spots_data:
        return {
            "recognized_spot": None,
            "confidence": 0,
            "recommendations": []
        }
    
    # 1. 调用百度API识别景点（在线程池中运行同步函数）
    loop = asyncio.get_event_loop()
    recognition = await loop.run_in_executor(None, recognize_landmark, image_bytes)
    
    if recognition is None or recognition.get('name') is None:
        # 识别失败，返回随机热门景点
        random_spots = get_random_spots(top_n)
        return {
            "recognized_spot": None,
            "confidence": 0,
            "recommendations": random_spots
        }
    
    recognized_name = map_landmark_name(recognition["name"])
    confidence = recognition.get("score", 0.5)
    
    # 2. 查询本地景点库
    matched_spot = None
    for spot in _spots_data:
        if spot['name'] == recognized_name:
            matched_spot = spot
            break
    
    if matched_spot is None:
        # 识别出的景点不在本地库，只返回AI识别的名称
        return {
            "recognized_spot": recognized_name,
            "confidence": 1.0,
            "matched": False,
            "recommendations": [{
                "id": 0,
                "name": recognized_name,
                "imageUrl": "",
                "intro": f"AI识别为「{recognized_name}」，该景点暂未收录。",
                "tags": ["未收录"],
                "match_reason": "",
                "confidence": 1.0,
                "rating": 0,
                "price": 0,
                "reviews": 0,
                "matched": False,
            }]
        }
    
    # 3. 匹配成功，返回100%匹配度
    return {
        "recognized_spot": matched_spot['name'],
        "confidence": 1.0,
        "matched": True,
        "recommendations": [{
            "id": matched_spot['id'],
            "name": matched_spot['name'],
            "imageUrl": _get_spot_image(matched_spot['name']),
            "intro": matched_spot['description'] or "暂无描述",
            "tags": [t.strip() for t in (matched_spot.get('tags', '') or '').split(',') if t.strip()][:3],
            "match_reason": "图片识别匹配成功",
            "confidence": 1.0,
            "rating": 4.5,
            "price": 0,
            "reviews": 0,
            "matched": True,
        }]
    }
