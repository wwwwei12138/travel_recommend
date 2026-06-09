"""
情感分析器
负责对评论进行情感分析，输出情感极性（正面/中性/负面）和情感分数

词库复用 utils 中的情感词库 (nlp/data/sentiment_lexicon.json)
支持基于评分和情感词的双重校验
"""

import json
import os
from typing import List, Dict, Optional, Tuple
from collections import Counter

from .utils import (
    get_content, get_rating, tokenize,
    get_lexicon as get_sentiment_lexicon,
    load_default_comments, auto_calculate_rating,
    batch_auto_calculate_ratings,
)


# ==================== 情感分析器 ====================

class SentimentAnalyzer:
    """
    情感分析器

    对评论进行情感分析，输出：
    - 情感极性: positive / neutral / negative
    - 情感分数: -1.0 ~ 1.0
    - 置信度: 高/中/低

    综合采用以下方式：
    1. 基于已有评分映射（若评论有明确rating>=4或<=2）
    2. 基于情感词库匹配评分（auto_calculate_rating）
    3. 两者结合，取置信度高的结果

    词库外置于 nlp/data/sentiment_lexicon.json
    """

    def __init__(self):
        self.lexicon = get_sentiment_lexicon()

    def analyze(self, content: str, rating: float = None) -> Dict:
        """
        分析单条评论的情感

        流程：
        1. 如果有有效评分（rating > 0），直接映射情感
        2. 否则用情感词库自动计算评分，再映射情感
        3. 同时输出情感分数（-1 ~ 1）、置信度、分析详情

        Args:
            content: 评论文本
            rating: 可选，已有的评分（1-5分）

        Returns:
            {
                'sentiment': 'positive' / 'neutral' / 'negative',
                'sentiment_score': -1.0 ~ 1.0,
                'rating': 1.0 ~ 5.0,
                'confidence': 'high' / 'medium' / 'low',
                'details': { 分析详情 },
            }

        Example:
            >>> analyzer = SentimentAnalyzer()
            >>> analyzer.analyze("非常震撼，太棒了")
            {'sentiment': 'positive', 'sentiment_score': 0.83, 'rating': 5.0, ...}
        """
        # 1. 确定评分
        final_rating = None
        use_original = False
        auto_detail = {}

        if rating is not None and rating > 0:
            final_rating = rating
            use_original = True
        else:
            final_rating, auto_detail = auto_calculate_rating(content)

        # 2. 映射情感极性
        sentiment, sentiment_score = self._rating_to_sentiment(final_rating)

        # 3. 计算置信度
        confidence = self._compute_confidence(content, final_rating, use_original)

        # 4. 详情
        _, auto_detail = auto_calculate_rating(content)

        details = {
            'method': 'original_rating' if use_original else 'auto_calculated',
            'auto_rating': auto_detail.get('raw_score', final_rating),
            'found_words': auto_detail.get('found_words', []),
            'unknown_tokens': auto_detail.get('unknown_tokens', []),
        }

        return {
            'sentiment': sentiment,
            'sentiment_score': sentiment_score,
            'rating': final_rating,
            'confidence': confidence,
            'details': details,
        }

    def _rating_to_sentiment(self, rating: float) -> Tuple[str, float]:
        """
        将评分映射为情感极性和分数
        映射关系：1分 -> -1.0, 3分 -> 0.0, 5分 -> 1.0
        """
        sentiment_score = (rating - 3.0) / 2.0
        sentiment_score = max(-1.0, min(1.0, sentiment_score))

        if rating >= 4.0:
            sentiment = 'positive'
        elif rating >= 3.0:
            sentiment = 'neutral'
        else:
            sentiment = 'negative'

        return sentiment, round(sentiment_score, 2)

    def _compute_confidence(self, content: str, rating: float, use_original: bool) -> str:
        """
        计算置信度
        - high: 原始评分有效 + 有匹配情感词
        - medium: 原始评分有效 或 有匹配情感词
        - low: 两者都无
        """
        _, detail = auto_calculate_rating(content)
        has_matched = len(detail.get('found_words', [])) > 0

        if use_original and has_matched:
            return 'high'
        elif use_original or has_matched:
            return 'medium'
        else:
            return 'low'

    def batch_analyze(self, comments: List[Dict]) -> List[Dict]:
        """
        批量分析情感

        Args:
            comments: 评论列表

        Returns:
            每条评论补充了 sentiment_analysis 字段
        """
        for comment in comments:
            content = get_content(comment)
            rating = get_rating(comment)
            result = self.analyze(content, rating)
            comment['sentiment_analysis'] = result

        return comments


# ==================== 对外接口 ====================

_analyzer_instance = None


def get_analyzer() -> SentimentAnalyzer:
    """获取全局情感分析器"""
    global _analyzer_instance
    if _analyzer_instance is None:
        _analyzer_instance = SentimentAnalyzer()
    return _analyzer_instance


def analyze_sentiment(content: str, rating: float = None) -> Dict:
    """
    分析单条评论的情感（对外接口）

    Args:
        content: 评论文本
        rating: 可选，已有评分

    Returns:
        情感分析结果字典
    """
    analyzer = get_analyzer()
    return analyzer.analyze(content, rating)


def batch_analyze_sentiment(comments: List[Dict]) -> List[Dict]:
    """批量分析情感（对外接口）"""
    analyzer = get_analyzer()
    return analyzer.batch_analyze(comments)
