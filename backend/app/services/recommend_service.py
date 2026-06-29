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
    cursor.execute("SELECT id, name, description, tags, semantic_tags, image_url, buy_url FROM spots")
    _spots_data = cursor.fetchall()
    cursor.close()
    
    if not _spots_data:
        print("⚠️ 未找到景点数据，请先初始化数据库")
        return
    
    # 构建文档：景点名称 + 描述 + 标签 + 语义标签(如果有)
    documents = []
    for spot in _spots_data:
        semantic = ""
        if spot.get("semantic_tags"):
            try:
                import json
                st = json.loads(spot["semantic_tags"])
                semantic = " ".join(st.get("scenes", [])) + " " + \
                           " ".join(st.get("feelings", [])) + " " + \
                           " ".join(st.get("activities", [])) + " " + \
                           " ".join(st.get("landscape_types", [])) + " " + \
                           " ".join(st.get("keywords_extended", [])) + " " + \
                           st.get("short_description", "")
            except:
                pass
        text = f"{spot['name']} {spot['description'] or ''} {spot['tags'] or ''} {semantic}"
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
    """构建景点文本用于意图分析（含语义标签）"""
    base = f"{spot['name']} {spot.get('description', '') or ''} {spot.get('tags', '') or ''}"
    if spot.get("semantic_tags"):
        try:
            import json
            st = json.loads(spot["semantic_tags"])
            semantic = " ".join(st.get("scenes", [])) + " " + \
                       " ".join(st.get("feelings", [])) + " " + \
                       " ".join(st.get("activities", [])) + " " + \
                       " ".join(st.get("landscape_types", [])) + " " + \
                       " ".join(st.get("keywords_extended", []))
            return base + " " + semantic
        except:
            pass
    return base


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

    # 关键词扩展：将口语化表达转换为语义标签中已有的具体词
    keyword_expansion_map = {
        '一家三口': '家庭游',
        '带小孩': '亲子游',
        '带娃': '亲子游',
        '遛娃': '亲子游',
        '男女朋友': '情侣游',
        '谈恋爱': '情侣游',
        '看海': '海景',
        '看风景': '自然风光',
        '吃东西': '美食',
    }
    for phrase, replacement in keyword_expansion_map.items():
        if phrase in query and replacement not in keywords:
            keywords.append(replacement)

    # 过滤通用词（这些词无法区分景点）
    generic_stopwords = {'哪里', '什么', '怎么', '可以', '这个', '那个', '一个', '地方', '这些', '那些', 
                         '知道', '一些', '还有', '真的', '不是', '因为', '所以', '然后', '非常',
                         '比较', '特别', '可能', '应该', '已经', '很多', '太', '很', '好', '挺',
                         '之后', '之后', '哦', '呵', '哈', '嘿', '啦', '咯', '哟', '呗', '相关',
                         '三口', '一家', '散散心', '散心', '出去走', '出去', '好玩'}
    keywords = [k for k in keywords if k not in generic_stopwords]

    # ============ 第2步：使用 nlp 情感分析用户查询 ============
    sentiment_result = nlp_analyze_sentiment(query)
    sentiment = sentiment_result.get('sentiment', 'neutral')

    # ============ 第3步：TF-IDF相似度计算 ============
    query_vec = _tfidf_vectorizer.transform([query])
    similarities = cosine_similarity(query_vec, _tfidf_matrix).flatten()

    # ============ 第4步：综合匹配评分并排序 ============
    scored_spots = []
    intent_lexicon = get_intent_lexicon()

    # 预解析所有景点的语义标签
    spot_semantics = []
    for spot in _spots_data:
        semantic_data = {"scenes": [], "feelings": [], "activities": [],
                         "seasons": [], "crowd_types": [], "landscape_types": [],
                         "keywords_extended": [], "short_description": ""}
        if spot.get("semantic_tags"):
            try:
                import json
                st = json.loads(spot["semantic_tags"])
                for k in semantic_data:
                    v = st.get(k, [])
                    semantic_data[k] = v if isinstance(v, list) else [str(v)]
                if st.get("short_description"):
                    semantic_data["short_description"] = st["short_description"]
            except:
                pass
        spot_semantics.append(semantic_data)

    def _semantic_text(idx):
        """获取景点所有语义标签拼接文本"""
        s = spot_semantics[idx]
        sp = _spots_data[idx]
        parts = [sp['name'], sp.get('tags',''), sp.get('description','')]
        for k in ["scenes","feelings","activities","crowd_types","landscape_types","keywords_extended"]:
            parts.extend(s[k])
        parts.append(s.get("short_description",""))
        return " ".join(parts)

    # ============ 双阶段匹配 ============
    # 阶段1：精确匹配 — 关键词精确命中景点名/标签/描述/语义标签
    # 阶段2：模糊匹配 — 语义相似度、意图匹配、字符级模糊匹配
    exact_matched = []    # 精确匹配结果
    fuzzy_matched = []    # 模糊匹配结果

    for idx, spot in enumerate(_spots_data):
        name = spot['name'] or ''
        tags = spot.get('tags', '') or ''
        desc = spot.get('description', '') or ''
        sem = spot_semantics[idx]
        sem_text = _semantic_text(idx)
        all_text = name + " " + tags + " " + desc + " " + sem_text

        tfidf_score = similarities[idx]
        match_reasons = []
        is_exact = False

        # === 阶段1：精确匹配 ===
        # 步骤1a：先检查关键词是否是景点名（最高优先级）
        name_match = False
        for kw in keywords:
            if kw == name or (len(kw) >= 2 and (kw in name or name in kw)):
                exact_matched.append((idx, 1.0, [f"与「{name}」精确匹配"]))
                name_match = True
                break
        if name_match:
            continue
        
        exact_kw = []
        # 风景词：只检查景点名/景观类型/场景（确保匹配到真正有海的景点）
        scene_kw_set = {'海边','海滩','大海','海景','沙滩','海滨','海岛','湖','江','海','山','自然风光','山水','湖泊','森林','草原','雪山'}
        
        for kw in keywords:
            # 风景词 → 只匹配景观相关字段
            if kw in scene_kw_set or any(sk in kw for sk in scene_kw_set) or any(kw in sk for sk in scene_kw_set):
                landscape_text = " ".join(sem["landscape_types"] + sem["scenes"])
                if kw in name or kw in tags or kw in desc or kw in landscape_text:
                    exact_kw.append(kw)
                    is_exact = True
            # 城市词 → 匹配城市字段
            elif kw in spot.get('city','') or spot.get('city','') in kw:
                exact_kw.append(kw)
                is_exact = True
                if spot.get('city'):
                    match_reasons.append(f"位于「{spot['city']}」")
            # 其他词 → 正常匹配所有字段
            else:
                if kw in name or kw in tags or kw in desc or kw in sem_text:
                    exact_kw.append(kw)
                    is_exact = True
        
        if is_exact:
            # 去重
            unique_kw = list(dict.fromkeys(exact_kw))
            match_reasons.append(f"匹配关键词「{'、'.join(unique_kw[:3])}」")
            # 精确匹配基础分 + 额外加分
            score = 0.6 + min(0.4, len(exact_kw) * 0.15)
            exact_matched.append((idx, score, match_reasons))
            continue  # 精确命中就不走模糊匹配了

        # === 阶段2：模糊匹配 ===
        fuzzy_score = 0.0
        fuzzy_reasons = []

        # 2a. 关键词字符级模糊匹配
        for kw in keywords:
            if len(kw) >= 2:
                common = set(kw) & set(all_text)
                if len(common) >= max(1, len(kw) - 1):
                    fuzzy_score += 0.15

        # 2b. 意图匹配
        for cat, cat_score in intents.items():
            if cat_score <= 0:
                continue
            cat_name = intent_lexicon.get_category_name(cat)

            # 分类名在景点文本中
            if cat_name and cat_name != '通用':
                if cat_name in all_text:
                    fuzzy_score += 0.12
                    if '符合' not in str(fuzzy_reasons):
                        fuzzy_reasons.append(f"符合「{cat_name}」偏好")

            # 风景 → 景观类型
            if cat == 'scenery':
                for t in sem["landscape_types"] + sem["scenes"]:
                    scene_kw = ('山水','海边','湖泊','森林','草原','沙漠','雪山','峡谷','海滩','大海','沙滩','海滨','海岛','山景','江景','湖景','海景','自然')
                    if any(sk in t for sk in scene_kw):
                        fuzzy_score += 0.15
                        break

            # 人群 → crowd_types
            if cat == 'audience':
                for t in sem["crowd_types"]:
                    for ck in ('亲子','家庭','情侣','浪漫','朋友','闺蜜','团建','独自'):
                        if ck in t:
                            fuzzy_score += 0.15
                            break

            # 活动
            if cat == 'activity':
                for t in sem["activities"]:
                    for ak in ('徒步','爬山','骑行','划船','滑雪','游泳','摄影','拍照','登山','散步','露营'):
                        if ak in t:
                            fuzzy_score += 0.15
                            break

        # 2c. TF-IDF语义相似度
        fuzzy_score += 0.2 * min(1.0, tfidf_score * 3)

        if fuzzy_score > 0.15:
            fuzzy_matched.append((idx, min(0.95, fuzzy_score), fuzzy_reasons))

    # 合并结果：精确匹配排前面（60%+分），模糊匹配排后面
    exact_matched.sort(key=lambda x: -x[1])
    fuzzy_matched.sort(key=lambda x: -x[1])
    combined = exact_matched + fuzzy_matched
    final_spots = combined[:top_n]

    # ============ 第5步：构建推荐结果 ============
    results = []
    for idx, match_score, match_reasons in final_spots:
        spot = _spots_data[idx]
        tags_str = spot.get('tags', '') or ''
        tags = [t.strip() for t in tags_str.split(',') if t.strip()]
        reason = "，".join(match_reasons) if match_reasons else "相关推荐"
        results.append({
            "id": spot['id'],
            "name": spot['name'],
            "imageUrl": _get_spot_image(spot['name']),
            "intro": spot['description'] or "暂无描述",
            "tags": tags[:3],
            "rating": 4.5,
            "price": 0,
            "reviews": 0,
            "match_score": round(match_score, 2),
            "match_reason": reason,
        })

    # 结果不足5个也不补充随机（只返回匹配到的）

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
