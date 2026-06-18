"""
nlp 模块 - 旅游评论智能分析

使用方式：
    from nlp import recommend, analyze_single, get_statistics

核心接口（供后端/前端同学调用）：
    recommend(comments, query, top_n=10, ...)  → 推荐最相关的评论
    analyze_single(content, rating=None)        → 分析单条评论
    get_statistics(comments)                    → 统计数据
    analyze_comments(comments)                  → 批量全流程分析
"""

from .recommender import (
    recommend,
    recommend_from_repository,
    analyze_single,
    get_statistics,
    analyze_comments,
)
from .repository import (
    JsonCommentRepository,
    DatabaseCommentRepository,
    get_comment_repository,
)

