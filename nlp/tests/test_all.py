"""
nlp 模块统一测试脚本

用法：
    # 静默运行（只输出概要）
    python -m nlp.tests.test_all

    # 详细输出（显示每条测试结果）
    python -m nlp.tests.test_all --verbose

    # 指定模拟评论数量
    python -m nlp.tests.test_all --pos 30 --neg 30

    # 单独测试某个模块
    python -m nlp.tests.test_all --module utils
    python -m nlp.tests.test_all --module recommender
"""

import json
import os
import sys
import time
import argparse
from collections import Counter
from typing import List, Dict


# 确保可以从项目根目录导入
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))


def _info(msg: str, verbose: bool = True):
    """测试用输出"""
    if verbose:
        print(f"  {msg}")


def _section(title: str):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}")


# ==================== 测试数据生成 ====================

POSITIVE_COMMENTS = [
    "导游讲解非常专业，对故宫的历史了解很透彻，学到了很多知识",
    "张导讲得太精彩了，全程3小时一点都不觉得累",
    "故宫的建筑太震撼了，红墙黄瓦，气势恢宏",
    "太和殿的壮观程度远超想象，真的是皇家气派",
    "非常不错的体验，不虚此行，强烈推荐",
    "来北京必去的景点，名不虚传",
    "网上预约很方便，刷身份证直接进去，效率很高",
    "门票价格很合理，60块钱逛一天太值了",
    "完美的旅行体验，故宫不愧是世界文化遗产",
    "建议早点去，人少的时候体验更好",
    "秋天的故宫简直美翻了，银杏叶配红墙绝了",
    "讲解和游览结合得很好，既看了风景又学了历史",
    "语音导览器很好用，讲解很详细",
    "导游很耐心，老人小孩的问题都一一回答，点赞",
    "学生票半价，对学生很友好",
    "带孩子来感受历史文化，收获满满",
    "珍宝馆里的藏品精美绝伦，令人叹为观止",
    "淡季来门票便宜，人又少，体验很好",
    "拍照圣地，随便一拍都是大片",
    "去了一次还想再去，每次都有新发现",
]

NEGATIVE_COMMENTS = [
    "人太多了，完全是在人海中移动，什么都看不到",
    "排队排了两个小时才进去，体验极差",
    "太拥挤了，旺季真的不适合来，全是人",
    "导游讲解太敷衍了，全程念稿子一样",
    "休息的地方太少了，走累了连坐的地方都没有",
    "餐饮又贵又难吃，建议自带干粮",
    "门票太贵了，性价比不高",
    "指示牌不清晰，在里面经常迷路",
    "预约系统太复杂了，搞了半天才约上",
    "工作人员态度冷漠，问路都不搭理",
    "暑期带孩子来简直灾难，人太多太热",
    "厕所排队太久了，卫生条件也一般",
    "讲解器经常断连，体验很差",
    "开放的场馆越来越少，很多地方都在维修",
    "停车场离景区太远了，要走二十分钟",
    "里面的水卖得太贵了，外面2块里面10块",
    "导游一直看手机，很不专业",
    "遮阳的地方太少，大太阳底下晒死了",
    "节假日千万别来，人挤人太难受了",
    "退票政策不合理，提前三天退票还要手续费",
]


def _make_test_comments(pos_count: int = 20, neg_count: int = 20) -> List[Dict]:
    """生成简洁的测试评论数据"""
    import random
    comments = []
    for i, text in enumerate(random.sample(POSITIVE_COMMENTS, min(pos_count, len(POSITIVE_COMMENTS)))):
        rating = round(4.0 + random.random(), 1)
        comments.append({
            'comment_id': 900000000 + i,
            'content': text,
            'rating': min(5.0, rating),
            'user_name': f'用户{i}',
            'date': '2025-01-01',
        })
    for i, text in enumerate(random.sample(NEGATIVE_COMMENTS, min(neg_count, len(NEGATIVE_COMMENTS)))):
        rating = round(1.0 + random.random(), 1)
        comments.append({
            'comment_id': 900000000 + pos_count + i,
            'content': text,
            'rating': max(1.0, rating),
            'user_name': f'用户{pos_count + i}',
            'date': '2025-01-01',
        })
    random.shuffle(comments)
    return comments


# ==================== 测试用例 ====================

def test_utils(verbose: bool = True) -> int:
    """测试 utils 模块"""
    from nlp.utils import (
        tokenize, extract_keywords, extract_keywords_from_text,
        auto_calculate_rating, get_content, get_rating,
        text_segmentation, get_lexicon,
    )

    fails = 0

    # 1. 分词
    _info("分词测试...", verbose)
    result = tokenize("故宫博物院真的很壮观，导游讲解非常详细")
    assert len(result) >= 3, f"分词结果过少: {result}"
    _info(f"  分词结果: {result[:8]}", verbose)

    # 2. 自动评分
    _info("自动评分测试...", verbose)
    rating, detail = auto_calculate_rating("非常震撼！太棒了，不虚此行")
    assert rating >= 3.0, f"好评评分异常: {rating}"
    _info(f"  好评: [{rating}分] 匹配词: {detail['found_words'][:5]}", verbose)

    rating2, _ = auto_calculate_rating("太差了，完全是浪费时间，千万别去")
    assert rating2 <= 3.0, f"差评评分异常: {rating2}"
    _info(f"  差评: [{rating2}分]", verbose)

    # 3. 空值处理
    rating3, _ = auto_calculate_rating("")
    assert rating3 == 3.0, f"空文本评分异常: {rating3}"
    _info(f"  空文本得分: {rating3} (应为3.0)", verbose)

    # 4. 关键词提取
    _info("关键词提取测试...", verbose)
    comments = _make_test_comments(5, 5)
    kw = extract_keywords(comments, top_n=5)
    assert len(kw) > 0, "关键词提取为空"
    _info(f"  Top5关键词: {kw}", verbose)

    # 5. 分词分析
    _info("分词分析测试...", verbose)
    seg = text_segmentation("故宫的建筑太震撼了")
    assert len(seg['tokens']) > 0, "分词分析结果为空"
    assert len(seg['words_with_pos']) > 0, "词性标注为空"
    _info(f"  词性标注: {seg['words_with_pos'][:5]}", verbose)

    if fails == 0:
        _info("  utils 测试通过!", verbose)
    return fails


def test_sentiment(verbose: bool = True) -> int:
    """测试情感分析"""
    from nlp.sentiment_analyzer import analyze_sentiment, batch_analyze_sentiment
    from nlp.utils import get_content

    fails = 0

    # 1. 正面
    result = analyze_sentiment("非常震撼！太棒了，不虚此行")
    assert result['sentiment'] == 'positive', f"正面情感判断错误: {result['sentiment']}"
    assert result['sentiment_score'] > 0, f"正面情感分数应为正数: {result['sentiment_score']}"
    _info(f"  正面: {result['sentiment']} (分数: {result['sentiment_score']})", verbose)

    # 2. 负面
    result = analyze_sentiment("太差了，完全是浪费时间")
    assert result['sentiment'] == 'negative', f"负面情感判断错误: {result['sentiment']}"
    _info(f"  负面: {result['sentiment']} (分数: {result['sentiment_score']})", verbose)

    # 3. 带评分
    result = analyze_sentiment("还行吧", rating=3.0)
    assert result['sentiment'] == 'neutral', f"中性情感判断错误: {result['sentiment']}"
    _info(f"  中性(带评分): {result['sentiment']} (置信度: {result['confidence']})", verbose)

    # 4. 批量
    comments = _make_test_comments(5, 5)
    batch_analyze_sentiment(comments)
    has_field = all('sentiment_analysis' in c for c in comments)
    assert has_field, "批量分析未添加 sentiment_analysis 字段"
    _info(f"  批量分析: {len(comments)}条完成", verbose)

    if fails == 0:
        _info("  sentiment_analyzer 测试通过!", verbose)
    return fails


def test_intent(verbose: bool = True) -> int:
    """测试意图提取"""
    from nlp.intent_extractor import extract_intent, batch_extract_intents, get_intent_lexicon

    fails = 0

    lexicon = get_intent_lexicon()
    _info(f"意图分类数: {len(lexicon.categories)}", verbose)

    # 1. 人群
    intents = extract_intent("适合亲子游")
    assert len(intents) > 0, "意图提取为空"
    _info(f"  '适合亲子游' → {intents}", verbose)

    # 2. 文化
    intents = extract_intent("历史底蕴深厚，古迹很多")
    assert len(intents) > 0, "文化意图提取为空"
    _info(f"  '历史古迹' → {intents}", verbose)

    # 3. 人流
    intents = extract_intent("人少景美")
    _info(f"  '人少景美' → {intents}", verbose)

    # 4. 空文本
    intents = extract_intent("")
    assert intents == {}, "空文本应返回空字典"
    _info(f"  空文本 → {{}} (正确)", verbose)

    # 5. 批量
    comments = _make_test_comments(10, 10)
    batch_extract_intents(comments)
    has_intent = all('intent_scores' in c for c in comments)
    assert has_intent, "批量提取未添加 intent_scores 字段"
    with_intent = sum(1 for c in comments if c.get('intent_scores'))
    _info(f"  批量提取: {len(comments)}条完成 (含意图: {with_intent}条)", verbose)

    if fails == 0:
        _info("  intent_extractor 测试通过!", verbose)
    return fails


def test_matcher(verbose: bool = True) -> int:
    """测试文本匹配"""
    from nlp.text_matcher import match_comments, analyze_query
    from nlp.intent_extractor import batch_extract_intents
    from nlp.sentiment_analyzer import batch_analyze_sentiment

    fails = 0

    comments = _make_test_comments(15, 15)
    comments = batch_extract_intents(comments)
    comments = batch_analyze_sentiment(comments)

    # 1. 查询分析
    info = analyze_query("人少景美的亲子游")
    assert 'main_intent' in info, "查询分析缺少 main_intent"
    assert 'keywords' in info, "查询分析缺少 keywords"
    _info(f"  查询分析: 意图={info.get('main_intent_name')}, 关键词={info.get('keywords')}", verbose)

    # 2. 匹配
    results = match_comments(comments, "亲子游", top_n=3)
    assert len(results) <= 3, f"结果数量异常: {len(results)}"
    if results:
        assert results[0]['match']['total_score'] > 0, "最佳匹配得分应为正数"
        assert 'reason' in results[0]['match'], "缺少推荐理由"
        _info(f"  最佳匹配: 总分={results[0]['match']['total_score']:.2f}, 理由={results[0]['match']['reason']}", verbose)
    _info(f"  匹配完成: {len(results)}条结果", verbose)

    if fails == 0:
        _info("  text_matcher 测试通过!", verbose)
    return fails


def test_recommender(verbose: bool = True) -> int:
    """测试推荐器"""
    from nlp import recommend, analyze_single, get_statistics

    fails = 0
    comments = _make_test_comments(15, 15)

    # 1. 推荐
    _info("推荐接口测试...", verbose)
    result = recommend(comments, "人少景美的亲子游", top_n=3)
    assert result['success'], "推荐失败"
    assert result['matched_count'] <= 3, f"结果数量异常: {result['matched_count']}"
    assert 'query_analysis' in result, "缺少 query_analysis"
    assert 'statistics' in result, "缺少 statistics"
    _info(f"  查询: {result['query']}", verbose)
    _info(f"  匹配: {result['matched_count']}条", verbose)
    if result['results']:
        _info(f"  第一条: {result['results'][0]['content'][:40]}...", verbose)
        _info(f"  理由: {result['results'][0]['reason']}", verbose)

    # 2. 带过滤
    _info("推荐+过滤测试...", verbose)
    filtered = recommend(comments, "亲子游", top_n=3, min_rating=4.0)
    assert filtered['success'], "带过滤推荐失败"
    _info(f"  最低评分4.0过滤: {filtered['matched_count']}条", verbose)

    # 3. 空数据
    _info("空数据处理测试...", verbose)
    empty = recommend([], "测试")
    assert not empty['success'], "空数据应返回失败"
    _info(f"  空评论: success={empty['success']}", verbose)

    # 4. 单条分析
    _info("单条分析测试...", verbose)
    single = analyze_single("故宫很壮观，讲解非常详细")
    assert single['success'], "单条分析失败"
    assert 'sentiment_analysis' in single, "缺少情感分析"
    assert 'intent_analysis' in single, "缺少意图分析"
    _info(f"  情感: {single['sentiment_analysis']['sentiment']}", verbose)
    _info(f"  意图: {single['intent_analysis']['main_intent']}", verbose)
    _info(f"  关键词: {single['keywords']}", verbose)

    # 5. 统计
    _info("统计接口测试...", verbose)
    stats = get_statistics(comments)
    assert stats['total'] == len(comments), f"统计总数异常: {stats['total']}"
    assert 'avg_rating' in stats, "缺少 avg_rating"
    assert 'sentiment_distribution' in stats, "缺少情感分布"
    assert 'top_keywords' in stats, "缺少关键词"
    _info(f"  总数: {stats['total']}, 平均分: {stats['avg_rating']}", verbose)
    _info(f"  Top关键词: {stats['top_keywords'][:5]}", verbose)

    if fails == 0:
        _info("  recommender 测试通过!", verbose)
    return fails


# ==================== 主入口 ====================

def main():
    parser = argparse.ArgumentParser(description='nlp 模块测试')
    parser.add_argument('--verbose', '-v', action='store_true', help='详细输出')
    parser.add_argument('--pos', type=int, default=20, help='好评数量')
    parser.add_argument('--neg', type=int, default=20, help='差评数量')
    parser.add_argument('--module', '-m', choices=['all', 'utils', 'sentiment', 'intent', 'matcher', 'recommender'],
                        default='all', help='测试模块')
    args = parser.parse_args()

    verbose = args.verbose

    # 模块映射
    modules = {
        'utils': ('工具模块', test_utils),
        'sentiment': ('情感分析', test_sentiment),
        'intent': ('意图提取', test_intent),
        'matcher': ('文本匹配', test_matcher),
        'recommender': ('推荐器', test_recommender),
    }

    if args.module != 'all':
        modules = {args.module: modules[args.module]}

    print(f"nlp 模块综合测试")
    print(f"{'='*60}")
    print(f"测试模式: {'详细' if verbose else '简洁'} | 评论: {args.pos}好评 + {args.neg}差评")
    print()

    total_fails = 0
    for name, (label, test_func) in modules.items():
        print(f"\n{'─'*50}")
        print(f"  {label}")
        print(f"{'─'*50}")
        try:
            t0 = time.time()
            fails = test_func(verbose)
            elapsed = time.time() - t0
            if fails == 0:
                print(f"  [OK] {label} 通过 ({elapsed:.2f}s)")
            else:
                print(f"  [FAIL] {label} 失败 {fails} 项")
            total_fails += fails
        except Exception as e:
            print(f"  [FAIL] {label} 异常: {e}")
            total_fails += 1
            import traceback
            traceback.print_exc()

    print(f"\n{'='*60}")
    if total_fails == 0:
        print(f"  [OK] 全部测试通过!")
    else:
        print(f"  [FAIL] 共 {total_fails} 项测试失败")
    print(f"{'='*60}")

    return total_fails


if __name__ == "__main__":
    sys.exit(main())
