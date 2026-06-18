"""
整合推荐器
提供对外统一接口，方便后端和前端同学调用

将前四步串联成一个完整流程：
1. utils — 数据加载、自动评分
2. intent_extractor — 意图提取
3. sentiment_analyzer — 情感分析
4. text_matcher — 文本匹配

初始化时自动加载并学习词库，后续调用无需额外操作。
返回数据均为结构化的JSON，无多余打印。
"""

import json
import os
import time
from typing import List, Dict, Optional
from collections import Counter

from .utils import (
    get_content, get_rating, tokenize,
    extract_keywords, extract_keywords_from_text,
    load_comments_from_json, load_default_comments,
    auto_calculate_rating, batch_auto_calculate_ratings,
    get_lexicon, learn_lexicon_from_comments,
)
from .intent_extractor import (
    extract_intent, batch_extract_intents,
    learn_intent_lexicon, get_intent_lexicon,
    compute_intent_distribution,
)
from .sentiment_analyzer import (
    analyze_sentiment, batch_analyze_sentiment,
)
from .text_matcher import (
    match_comments, analyze_query, get_matcher,
)
from .repository import CommentRepository, JsonCommentRepository


# ==================== 推荐器 ====================

class Recommender:
    """
    整合推荐器（对外统一接口）

    初始化时自动完成：
    - 加载情感词库和意图词库
    - 从所有可用数据中学习扩充词库
    
    提供以下接口：
    1. analyze_comments(comments) — 全流程分析
    2. recommend(comments, query, top_n) — 推荐接口（核心）
    3. analyze_single(content) — 单条分析
    4. get_statistics(comments) — 统计信息

    后端同学只需传入评论数据和一个查询字符串，即可获得结构化的JSON结果。
    前端同学可直接将返回结果渲染，无需额外处理。
    """

    def __init__(self):
        # 初始化时加载词库。自动学习会改写词库文件，默认关闭。
        self.lexicon = get_lexicon()
        self.intent_lexicon = get_intent_lexicon()
        if os.environ.get('NLP_AUTO_LEARN', '0') == '1':
            self._auto_learn_lexicon()

    def _auto_learn_lexicon(self):
        """初始化时自动从已有数据学习词库"""
        try:
            real = load_default_comments()
            if real:
                learn_lexicon_from_comments(real, min_freq=2)
                learn_intent_lexicon(real, min_freq=2)
        except Exception:
            pass  # 静默处理，不影响主流程

    # -------------------- 全流程分析 --------------------

    def analyze_comments(self, comments: List[Dict]) -> List[Dict]:
        """
        对评论进行全流程分析

        流程：
        1. 自动评分
        2. 意图提取
        3. 情感分析

        Args:
            comments: 原始评论列表

        Returns:
            补充了 auto_rating, intent_scores, sentiment_analysis 字段的评论列表
        """
        comments = [dict(comment) for comment in comments]
        comments = batch_auto_calculate_ratings(comments)
        comments = batch_extract_intents(comments)
        comments = batch_analyze_sentiment(comments)
        return comments

    # -------------------- 推荐接口（核心） --------------------

    def recommend(
        self,
        comments: List[Dict],
        query: str,
        top_n: int = 10,
        min_rating: float = None,
        sentiment_filter: str = None,
        intent_filter: str = None,
    ) -> Dict:
        """
        根据用户查询推荐最相关的评论

        流程：
        1. 分析用户查询（意图+关键词）
        2. 对评论进行全流程分析（若未分析过）
        3. 文本匹配器计算匹配度并排序
        4. 支持可选过滤条件
        5. 返回结构化JSON结果

        Args:
            comments: 评论列表（每条需包含 content/text 字段）
            query: 用户查询文本
            top_n: 返回前N条
            min_rating: 最低评分过滤（如 4.0 表示只返回4分以上）
            sentiment_filter: 情感过滤 'positive'/'negative'/'neutral'
            intent_filter: 意图ID过滤 'culture'/'crowd'/'scenery'/...
                          (参考 intent_lexicon.json 中的 categories)

        Returns:
            {
                "success": true,
                "query": "人少景美的亲子游",
                "query_analysis": {
                    "main_intent": "人群",
                    "intents": {"crowd": 1.0, "audience": 1.0},
                    "keywords": ["亲子", "人少", "景美"],
                    "preferred_sentiment": "positive"
                },
                "total_comments": 100,
                "matched_count": 10,
                "results": [
                    {
                        "rank": 1,
                        "content": "...",
                        "rating": 4.5,
                        "sentiment": "positive",
                        "sentiment_score": 0.75,
                        "main_intent": "人群",
                        "intent_scores": {"audience": 1.0, "scenery": 0.5},
                        "match_score": 0.85,
                        "match_detail": {
                            "intent_score": 1.0,
                            "sentiment_score": 0.8,
                            "keyword_score": 0.6,
                            "matched_keywords": ["亲子", "人少"]
                        },
                        "reason": "与您关注的「人群」相关，包含您提到的「亲子、人少」",
                        "user_name": "游客",
                        "date": "2025-03-15"
                    }
                ],
                "statistics": {
                    "positive_count": 50,
                    "negative_count": 50,
                    "neutral_count": 0,
                    "avg_rating": 3.05
                },
                "elapsed_ms": 12.5
            }
        """
        start_time = time.time()

        if not comments:
            return {
                'success': False,
                'error': '评论列表为空',
                'elapsed_ms': 0,
            }
        if not query or not str(query).strip():
            return {
                'success': False,
                'error': '查询内容为空',
                'elapsed_ms': 0,
            }

        top_n = max(1, int(top_n or 10))

        # 1. 分析用户查询
        query_info = analyze_query(query)

        # 2. 确保评论已分析（只分析未分析的）
        needs_analysis = any(
            not (c.get('intent_scores') and c.get('sentiment_analysis'))
            for c in comments
        )
        if needs_analysis:
            comments = self.analyze_comments(comments)

        # 3. 应用过滤
        original_count = len(comments)
        filtered = comments
        if min_rating is not None:
            filtered = [c for c in filtered if get_rating(c) >= min_rating]
        if sentiment_filter:
            filtered = [c for c in filtered
                        if c.get('sentiment_analysis', {}).get('sentiment') == sentiment_filter]
        if intent_filter:
            filtered = [c for c in filtered
                        if intent_filter in c.get('intent_scores', {})]

        # 4. 匹配
        matcher = get_matcher()
        match_results = matcher.match_comments(filtered, query, top_n=top_n, query_info=query_info)

        # 5. 构建返回结果
        results = []
        for r in match_results:
            comment = r['comment']
            match = r['match']
            intent_scores = comment.get('intent_scores', {})
            sentiment_analysis = comment.get('sentiment_analysis', {})

            results.append({
                'rank': r['rank'],
                'content': get_content(comment)[:200],
                'rating': get_rating(comment),
                'sentiment': sentiment_analysis.get('sentiment', 'unknown'),
                'sentiment_score': sentiment_analysis.get('sentiment_score', 0),
                'main_intent': comment.get('main_intent_name', '未分类'),
                'intent_scores': intent_scores,
                'match_score': match['total_score'],
                'match_detail': {
                    'intent_score': match['intent_score'],
                    'sentiment_score': match['sentiment_score'],
                    'keyword_score': match['keyword_score'],
                    'rating_score': match.get('rating_score', 0),
                    'matched_keywords': match.get('matched_keywords', []),
                },
                'reason': match.get('reason', ''),
                'user_name': comment.get('user_name', ''),
                'date': comment.get('date', ''),
            })

        elapsed_ms = round((time.time() - start_time) * 1000, 1)

        return {
            'success': True,
            'query': query,
            'query_analysis': {
                'main_intent': query_info.get('main_intent_name', '通用'),
                'intents': query_info.get('intents', {}),
                'keywords': query_info.get('keywords', []),
                'preferred_sentiment': query_info.get('preferred_sentiment', 'positive'),
            },
            'total_comments': original_count,
            'filtered_count': len(filtered),
            'matched_count': len(results),
            'results': results,
            'statistics': {
                'positive_count': sum(1 for c in filtered if
                                       c.get('sentiment_analysis', {}).get('sentiment') == 'positive'),
                'negative_count': sum(1 for c in filtered if
                                       c.get('sentiment_analysis', {}).get('sentiment') == 'negative'),
                'neutral_count': sum(1 for c in filtered if
                                      c.get('sentiment_analysis', {}).get('sentiment') == 'neutral'),
                'avg_rating': round(sum(get_rating(c) for c in filtered) / len(filtered), 2) if filtered else 0,
            },
            'elapsed_ms': elapsed_ms,
        }

    def recommend_from_repository(
        self,
        query: str,
        repository: CommentRepository = None,
        spot_id: str = None,
        limit: int = None,
        top_n: int = 10,
        min_rating: float = None,
        sentiment_filter: str = None,
        intent_filter: str = None,
    ) -> Dict:
        """Recommend comments loaded through a repository port."""
        repository = repository or JsonCommentRepository()
        comments = repository.list_comments(spot_id=spot_id, limit=limit)
        result = self.recommend(
            comments,
            query,
            top_n=top_n,
            min_rating=min_rating,
            sentiment_filter=sentiment_filter,
            intent_filter=intent_filter,
        )
        result['source'] = getattr(repository, 'name', 'repository')
        result['spot_id'] = spot_id
        return result

    # -------------------- 单条分析 --------------------

    def analyze_single(self, content: str, rating: float = None) -> Dict:
        """
        分析单条评论

        Args:
            content: 评论文本
            rating: 可选，已有评分（1-5分）

        Returns:
            {
                "success": true,
                "content": "...",
                "rating": 4.5,
                "auto_rating": 4.5,
                "sentiment_analysis": {
                    "sentiment": "positive",
                    "sentiment_score": 0.75,
                    "confidence": "high"
                },
                "intent_analysis": {
                    "main_intent": "人群",
                    "all_intents": {"audience": 1.0, "scenery": 0.5}
                },
                "keywords": ["亲子", "人少", "景美"]
            }
        """
        if not content:
            return {'success': False, 'error': '内容为空'}

        auto_rating, rating_detail = auto_calculate_rating(content)
        final_rating = rating if (rating and rating > 0) else auto_rating

        sentiment = analyze_sentiment(content, final_rating)
        intents = self.intent_lexicon.extract_intent(content)
        main_intent = max(intents, key=intents.get) if intents else None
        main_intent_name = self.intent_lexicon.get_category_name(main_intent) if main_intent else '未分类'
        keywords = extract_keywords_from_text(content, top_n=10)

        return {
            'success': True,
            'content': content[:200],
            'rating': final_rating,
            'auto_rating': auto_rating,
            'sentiment_analysis': {
                'sentiment': sentiment.get('sentiment', 'neutral'),
                'sentiment_score': sentiment.get('sentiment_score', 0),
                'confidence': sentiment.get('confidence', 'low'),
            },
            'intent_analysis': {
                'main_intent': main_intent_name,
                'all_intents': intents,
            },
            'keywords': keywords,
        }

    # -------------------- 统计接口 --------------------

    def get_statistics(self, comments: List[Dict]) -> Dict:
        """
        获取评论统计信息

        Args:
            comments: 评论列表

        Returns:
            {
                "total": 100,
                "avg_rating": 3.05,
                "rating_distribution": {"1.0": 7, "2.0": 38, ...},
                "sentiment_distribution": {"positive": 50, "negative": 50},
                "intent_distribution": {"文化": 13, "活动": 8, ...},
                "top_keywords": ["故宫", "导游", "讲解", ...]
            }
        """
        if not comments:
            return {'total': 0}

        needs_analysis = any(
            not (c.get('intent_scores') and c.get('sentiment_analysis'))
            for c in comments
        )
        if needs_analysis:
            comments = self.analyze_comments(comments)

        from .utils import compute_rating_distribution, compute_sentiment_distribution

        ratings = [get_rating(c) for c in comments if get_rating(c) > 0]

        return {
            'total': len(comments),
            'avg_rating': round(sum(ratings) / len(ratings), 2) if ratings else 0,
            'rating_distribution': compute_rating_distribution(comments),
            'sentiment_distribution': compute_sentiment_distribution(comments),
            'intent_distribution': compute_intent_distribution(comments),
            'top_keywords': extract_keywords(comments, top_n=20),
        }


# ==================== 全局实例 ====================

_recommender_instance = None


def get_recommender() -> Recommender:
    """获取全局推荐器实例（单例）"""
    global _recommender_instance
    if _recommender_instance is None:
        _recommender_instance = Recommender()
    return _recommender_instance


# ==================== 对外接口 ====================

def analyze_comments(comments: List[Dict]) -> List[Dict]:
    """
    批量分析评论

    Args:
        comments: 评论列表

    Returns:
        补充了分析字段的评论列表
    """
    return get_recommender().analyze_comments(comments)


def recommend(
    comments: List[Dict],
    query: str,
    top_n: int = 10,
    min_rating: float = None,
    sentiment_filter: str = None,
    intent_filter: str = None,
) -> Dict:
    """
    推荐接口（核心对外接口）

    后端同学只需传入评论数据和查询字符串，即可获得结构化的推荐结果。
    前端同学可直接渲染返回结果中的 results 列表。

    Args:
        comments: 评论列表（每条需包含 content/text 字段）
        query: 用户查询文本（如："人少景美的亲子游"）
        top_n: 返回前N条结果
        min_rating: 最低评分过滤，如 4.0
        sentiment_filter: 情感过滤 'positive' / 'negative' / 'neutral'
        intent_filter: 意图ID过滤 'culture' / 'crowd' / 'scenery' / 'activity' / 'season' / 'audience' / 'climate'

    Returns:
        结构化推荐结果，详见 Recommender.recommend 的文档

    Example:
        >>> result = recommend(comments, "人少景美的亲子游", top_n=5)
        >>> result['success']
        True
        >>> for r in result['results']:
        ...     print(f"#{r['rank']} {r['reason']}")
    """
    return get_recommender().recommend(
        comments, query, top_n=top_n,
        min_rating=min_rating,
        sentiment_filter=sentiment_filter,
        intent_filter=intent_filter,
    )


def recommend_from_repository(
    query: str,
    repository: CommentRepository = None,
    spot_id: str = None,
    limit: int = None,
    top_n: int = 10,
    min_rating: float = None,
    sentiment_filter: str = None,
    intent_filter: str = None,
) -> Dict:
    """Load comments from JSON/database repository and run recommendation."""
    return get_recommender().recommend_from_repository(
        query=query,
        repository=repository,
        spot_id=spot_id,
        limit=limit,
        top_n=top_n,
        min_rating=min_rating,
        sentiment_filter=sentiment_filter,
        intent_filter=intent_filter,
    )


def analyze_single(content: str, rating: float = None) -> Dict:
    """
    单条评论分析

    Args:
        content: 评论文本
        rating: 可选，已有评分

    Example:
        >>> result = analyze_single("故宫很壮观，讲解很详细")
        >>> result['sentiment_analysis']['sentiment']
        'positive'
    """
    return get_recommender().analyze_single(content, rating)


def get_statistics(comments: List[Dict]) -> Dict:
    """
    获取评论统计信息

    Args:
        comments: 评论列表
    """
    return get_recommender().get_statistics(comments)
