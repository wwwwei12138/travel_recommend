"""
文本匹配器
负责根据用户查询/偏好，从评论库中匹配最相关的评论

流程：
1. 用户输入查询（如"人少景美、适合亲子"）
2. 意图提取器分析用户偏好 → 提取意图分类和关键词
3. 情感分析器对每条评论评分
4. 文本匹配器综合评分：意图匹配度 + 情感匹配度 + 内容相似度
5. 返回排名最高的N条评论及推荐理由
"""

import json
import os
import re
import math
from typing import List, Dict, Optional, Tuple
from collections import Counter

from .utils import (
    get_content, get_rating, tokenize,
    extract_keywords, extract_keywords_from_text,
    load_default_comments,
)
from .intent_extractor import (
    get_intent_lexicon, extract_intent,
)
from .sentiment_analyzer import (
    get_analyzer, analyze_sentiment,
)


# ==================== 日志控制 ====================

_VERBOSE = os.environ.get('NLP_VERBOSE', '0') == '1'


def _log(*args, **kwargs):
    if _VERBOSE:
        print(*args, **kwargs)


# ==================== 文本匹配器 ====================

class TextMatcher:
    """
    文本匹配器

    根据用户查询/偏好，从评论库中匹配最相关的评论。

    匹配策略（综合评分）：
    1. 意图匹配度 (40%) — 用户意图与评论意图的匹配程度
    2. 情感匹配度 (30%) — 用户期望的情感倾向与评论情感的匹配程度
    3. 关键词匹配度 (30%) — 用户关键词在评论中的出现频率

    词库外置于 nlp/data/intent_lexicon.json
    """

    def __init__(self):
        self.intent_lexicon = get_intent_lexicon()
        self.analyzer = get_analyzer()

    def analyze_query(self, query: str) -> Dict:
        """
        分析用户查询，提取意图和关键词

        流程：
        1. 意图提取器提取查询的意图分类
        2. jieba TF-IDF提取关键词
        3. 判断情感倾向偏好（正面/中性/负面）

        Args:
            query: 用户输入的查询文本

        Returns:
            {
                'intents': {分类ID: 得分},
                'main_intent': 主要意图分类ID,
                'main_intent_name': 主要意图中文名,
                'keywords': [关键词列表],
                'preferred_sentiment': 期望的情感倾向,
            }

        Example:
            >>> matcher = TextMatcher()
            >>> matcher.analyze_query("人少景美的亲子游")
            {
                'intents': {'crowd': 1.0, 'audience': 1.0},
                'main_intent': 'audience',
                'main_intent_name': '人群',
                'keywords': ['人少景美', '亲子'],
                'preferred_sentiment': 'positive',
            }
        """
        if not query:
            return {}

        # 提取意图
        intents = self.intent_lexicon.extract_intent(query)

        # 确定主要意图
        main_intent = None
        main_intent_name = '通用'
        if intents:
            main_intent = max(intents, key=intents.get)
            main_intent_name = self.intent_lexicon.get_category_name(main_intent)

        # 提取关键词
        keywords = extract_keywords_from_text(query, top_n=10)

        # 判断情感倾向偏好
        sentiment_result = self.analyzer.analyze(query)
        preferred_sentiment = sentiment_result.get('sentiment', 'positive')

        return {
            'intents': intents,
            'main_intent': main_intent,
            'main_intent_name': main_intent_name,
            'keywords': keywords,
            'preferred_sentiment': preferred_sentiment,
        }

    def match_comment(self, comment: Dict, query_info: Dict) -> Dict:
        """
        计算单条评论与用户查询的匹配度

        流程：
        1. 意图匹配度（intent_score, 40%）— 评论的意图分类与用户查询的意图是否一致
        2. 情感匹配度（sentiment_score, 30%）— 评论的情感倾向是否符合用户期望
        3. 关键词匹配度（keyword_score, 30%）— 用户的关键词在评论中是否出现
        4. 综合评分 = 0.4 * intent_score + 0.3 * sentiment_score + 0.3 * keyword_score

        Args:
            comment: 待匹配的评论
            query_info: analyze_query 的输出

        Returns:
            {
                'total_score': 综合评分 (0-1),
                'intent_score': 意图匹配度 (0-1),
                'sentiment_score': 情感匹配度 (0-1),
                'keyword_score': 关键词匹配度 (0-1),
                'matched_keywords': 匹配到的关键词,
                'reason': 推荐理由,
            }
        """
        content = get_content(comment)
        if not content:
            return {'total_score': 0, 'reason': '无内容'}

        # 1. 意图匹配度 (40%)
        intent_score = self._compute_intent_score(comment, query_info)

        # 2. 情感匹配度 (30%)
        sentiment_score = self._compute_sentiment_score(comment, query_info)

        # 3. 关键词匹配度 (30%)
        keyword_score, matched_kw = self._compute_keyword_score(content, query_info)

        # 4. 评分质量 (15%)
        rating_score = self._compute_rating_score(comment)

        # 综合评分: intent + keyword + sentiment + rating quality
        total_score = (
            0.35 * intent_score
            + 0.30 * keyword_score
            + 0.20 * sentiment_score
            + 0.15 * rating_score
        )
        total_score = round(min(1.0, total_score), 4)

        # 推荐理由
        reason = self._generate_reason(comment, query_info, matched_kw, total_score)

        return {
            'total_score': total_score,
            'intent_score': round(intent_score, 4),
            'sentiment_score': round(sentiment_score, 4),
            'keyword_score': round(keyword_score, 4),
            'rating_score': round(rating_score, 4),
            'matched_keywords': matched_kw,
            'reason': reason,
        }

    def _compute_intent_score(self, comment: Dict, query_info: Dict) -> float:
        """
        计算意图匹配度

        如果评论的主要意图与用户查询的主要意图一致 → 高分
        如果评论有匹配其他意图 → 中分
        如果无匹配 → 低分
        """
        comment_intents = comment.get('intent_scores', {}) or {}
        query_intents = query_info.get('intents', {}) or {}

        if not query_intents:
            return 0.5
        if not comment_intents:
            return 0.2

        common = set(comment_intents) & set(query_intents)
        if not common:
            return 0.2

        overlap = sum(min(comment_intents[k], query_intents[k]) for k in common)
        query_total = sum(query_intents.values()) or 1.0
        comment_total = sum(comment_intents.values()) or 1.0
        recall = overlap / query_total
        precision = overlap / comment_total
        score = 0.65 * recall + 0.35 * precision

        if query_info.get('main_intent') in comment_intents:
            score += 0.15

        return max(0.2, min(1.0, score))

    def _compute_sentiment_score(self, comment: Dict, query_info: Dict) -> float:
        """
        计算情感匹配度

        如果评论的情感与用户期望的情感一致 → 高分
        否则 → 中低分
        """
        comment_sentiment = comment.get('sentiment_analysis', {}).get('sentiment', 'positive')
        preferred = query_info.get('preferred_sentiment', 'positive')

        if comment_sentiment == preferred:
            return 1.0
        elif preferred == 'neutral':
            return 0.5
        elif comment_sentiment == 'neutral':
            return 0.5
        else:
            # 期望正面 vs 负面 → 低分
            return 0.2

    def _compute_keyword_score(self, content: str, query_info: Dict) -> Tuple[float, List[str]]:
        """
        计算关键词匹配度

        统计用户查询中的关键词在评论中的出现比例
        """
        keywords = query_info.get('keywords', [])
        if not keywords:
            return 0.5, []

        content_tokens = set(tokenize(content))
        matched = []
        for kw in keywords:
            if kw in content or kw in content_tokens:
                matched.append(kw)
                continue
            kw_tokens = set(tokenize(kw))
            if kw_tokens and kw_tokens & content_tokens:
                matched.append(kw)

        ratio = len(set(matched)) / len(keywords)

        return min(1.0, ratio + 0.15), list(dict.fromkeys(matched))

    def _compute_rating_score(self, comment: Dict) -> float:
        """Map 1-5 star rating into 0-1 quality score."""
        rating = get_rating(comment)
        if rating <= 0:
            return 0.5
        return max(0.0, min(1.0, (rating - 1.0) / 4.0))

    def _generate_reason(self, comment: Dict, query_info: Dict,
                         matched_kw: List[str], total_score: float) -> str:
        """生成推荐理由"""
        reasons = []

        # 意图匹配
        query_main = query_info.get('main_intent_name', '')
        comment_intents = comment.get('intent_scores', {})
        if query_main and query_main != '通用':
            if self._has_matching_intent(comment_intents, query_info):
                reasons.append(f"与您关注的「{query_main}」相关")

        # 关键词匹配
        if matched_kw:
            kw_str = '、'.join(matched_kw[:3])
            reasons.append(f"包含您提到的「{kw_str}」")

        # 情感倾向
        sentiment = comment.get('sentiment_analysis', {}).get('sentiment', '')
        if sentiment == 'positive':
            reasons.append("整体评价积极")
        elif sentiment == 'negative':
            reasons.append("整体评价偏负面")

        # 评分
        rating = get_rating(comment)
        if rating > 0:
            reasons.append(f"评分{rating}分")

        return '，'.join(reasons) if reasons else f"综合匹配度{round(total_score * 100)}%"

    def _has_matching_intent(self, comment_intents: Dict, query_info: Dict) -> bool:
        """检查评论意图是否与查询意图有匹配"""
        query_intents = query_info.get('intents', {})
        return bool(set(comment_intents.keys()) & set(query_intents.keys()))

    # -------------------- 批量匹配 & 排序 --------------------

    def match_comments(
        self,
        comments: List[Dict],
        query: str,
        top_n: int = 10,
        query_info: Dict = None,
    ) -> List[Dict]:
        """
        从评论列表中匹配与用户查询最相关的评论

        流程：
        1. 分析用户查询（意图+关键词）
        2. 对每条评论计算匹配度
        3. 按综合评分排序
        4. 返回前top_n条

        Args:
            comments: 评论列表（建议已预计算意图和情感）
            query: 用户查询文本
            top_n: 返回前N条

        Returns:
            [{
                'comment': 原始评论,
                'match': { 匹配详情 },
                'rank': 排名,
            }, ...]
        """
        # 分析查询
        query_info = query_info or self.analyze_query(query)
        _log(f"查询分析: 意图={query_info.get('main_intent_name')}, "
             f"关键词={query_info.get('keywords', [])}")

        # 计算每条评论的匹配度
        results = []
        for comment in comments:
            match_result = self.match_comment(comment, query_info)
            results.append({
                'comment': comment,
                'match': match_result,
            })

        # 按评分排序
        results.sort(
            key=lambda x: (
                x['match']['total_score'],
                get_rating(x['comment']),
                len(get_content(x['comment'])),
            ),
            reverse=True,
        )

        # 标记排名
        for i, r in enumerate(results[:top_n]):
            r['rank'] = i + 1

        return results[:top_n]


# ==================== 对外接口 ====================

_matcher_instance = None


def get_matcher() -> TextMatcher:
    """获取全局匹配器"""
    global _matcher_instance
    if _matcher_instance is None:
        _matcher_instance = TextMatcher()
    return _matcher_instance


def analyze_query(query: str) -> Dict:
    """分析用户查询（对外接口）"""
    matcher = get_matcher()
    return matcher.analyze_query(query)


def match_comments(comments: List[Dict], query: str, top_n: int = 10) -> List[Dict]:
    """
    匹配评论（对外接口）

    Args:
        comments: 评论列表
        query: 用户查询
        top_n: 返回条数

    Returns:
        匹配结果列表
    """
    matcher = get_matcher()
    return matcher.match_comments(comments, query, top_n=top_n)
