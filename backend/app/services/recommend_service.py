import jieba
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from snownlp import SnowNLP
from app.database import db
from app.services.baidu_api import recognize_landmark, map_landmark_name
import json
import asyncio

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
        "SELECT id, name, image_url, description, buy_url FROM spots ORDER BY heat_score DESC LIMIT %s",
        (top_n,)
    )
    spots = cursor.fetchall()
    cursor.close()
    
    return [
        {
            "id": spot['id'],
            "name": spot['name'],
            "image_url": spot['image_url'] or "https://picsum.photos/300/200",
            "description": spot['description'] or "暂无描述",
            "match_reason": "热门景点推荐",
            "buy_url": spot['buy_url'] or f"https://example.com/ticket/{spot['id']}"
        }
        for spot in spots
    ]


def generate_match_reason(keywords, spot, similarity):
    """生成匹配理由"""
    if similarity > 0.3:
        return f"高度匹配您的需求，相似度{int(similarity * 100)}%"
    
    spot_tags = spot.get('tags', '')
    spot_name = spot.get('name', '')
    for kw in keywords:
        if kw in spot_tags or kw in spot_name:
            return f"匹配您的'{kw}'偏好"
    
    return "根据您的描述推荐"


async def recommend_by_text(query: str, top_n: int = 5):
    """
    文本推荐核心逻辑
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
    
    # 1. 关键词提取（使用jieba）
    words = jieba.lcut(query)
    stopwords = {'的', '了', '在', '是', '我', '想', '去', '一个', '地方', '有', '和', '与', '或', '就', '都', '也', '还', '要', '会', '可以'}
    keywords = [w for w in words if len(w) > 1 and w not in stopwords]
    
    # 2. 情感分析
    s = SnowNLP(query)
    sentiment_score = s.sentiments
    if sentiment_score > 0.6:
        sentiment = "positive"
    elif sentiment_score < 0.4:
        sentiment = "negative"
    else:
        sentiment = "neutral"
    
    # 3. TF-IDF相似度计算
    query_vec = _tfidf_vectorizer.transform([query])
    similarities = cosine_similarity(query_vec, _tfidf_matrix).flatten()
    
    # 4. 获取Top-N结果（过滤相似度为0的）
    top_indices = similarities.argsort()[-top_n:][::-1]
    
    recommendations = []
    for idx in top_indices:
        if similarities[idx] > 0:
            spot = _spots_data[idx]
            match_reason = generate_match_reason(keywords, spot, similarities[idx])
            recommendations.append({
                "id": spot['id'],
                "name": spot['name'],
                "image_url": spot['image_url'] or "https://picsum.photos/300/200",
                "description": spot['description'] or "暂无描述",
                "match_reason": match_reason,
                "buy_url": spot['buy_url'] or f"https://example.com/ticket/{spot['id']}"
            })
    
    # 5. 如果相似度都为0或结果不足，补充热门景点
    if len(recommendations) < top_n:
        hot_spots = get_hot_spots(top_n - len(recommendations))
        recommendations.extend(hot_spots)
    
    return {
        "extracted_keywords": keywords[:5],
        "sentiment": sentiment,
        "recommendations": recommendations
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
            "image_url": spot['image_url'] or "https://picsum.photos/300/200",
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
        # 识别失败，返回热门景点
        return {
            "recognized_spot": None,
            "confidence": 0,
            "recommendations": get_hot_spots(top_n)
        }
    
    recognized_name = map_landmark_name(recognition["name"])
    confidence = recognition.get("score", 0.5)
    
    # 2. 查询本地景点库，找到匹配的景点
    matched_spot = None
    for spot in _spots_data:
        if spot['name'] == recognized_name:
            matched_spot = spot
            break
    
    if matched_spot is None:
        # 识别出的景点不在本地库，返回热门景点
        return {
            "recognized_spot": recognized_name,
            "confidence": confidence,
            "recommendations": get_hot_spots(top_n)
        }
    
    # 3. 构建推荐列表（先放识别出的景点本身）
    recommendations = []
    
    recommendations.append({
        "id": matched_spot['id'],
        "name": matched_spot['name'],
        "image_url": matched_spot['image_url'] or "https://picsum.photos/300/200",
        "description": matched_spot['description'] or "暂无描述",
        "match_reason": f"您上传的图片正是{matched_spot['name']}",
        "buy_url": matched_spot['buy_url'] or f"https://example.com/ticket/{matched_spot['id']}"
    })
    
    # 再添加相似景点（排除自身）
    similar_spots = await get_similar_spots_by_tags(matched_spot, top_n + 1)
    for spot in similar_spots:
        if spot['id'] != matched_spot['id'] and len(recommendations) < top_n:
            recommendations.append(spot)
    
    # 如果还不够，补充热门景点
    if len(recommendations) < top_n:
        hot_spots = get_hot_spots(top_n - len(recommendations))
        recommendations.extend(hot_spots)
    
    return {
        "recognized_spot": recognized_name,
        "confidence": confidence,
        "recommendations": recommendations
    }