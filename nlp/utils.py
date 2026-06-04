"""
工具函数模块
提供数据加载、文本预处理（基于jieba分词）、自动评分计算、词库学习等通用功能

词库独立存放在 nlp/data/sentiment_lexicon.json，便于维护和扩充。
支持根据已有评分的评论自动归纳新词，动态更新词库。
"""

import json
import csv
import os
import re
import copy
from typing import List, Dict, Optional, Tuple
from collections import Counter, defaultdict

import jieba
import jieba.analyse
import jieba.posseg as pseg


# ==================== 路径配置 ====================

def get_lexicon_path() -> str:
    """获取情感词库路径"""
    return os.path.join(os.path.dirname(__file__), "data", "sentiment_lexicon.json")


def get_crawler_data_dir() -> str:
    """获取爬虫数据目录"""
    return os.path.join(os.path.dirname(__file__), "crawler", "data")


# ==================== 词库管理 ====================

class SentimentLexicon:
    """
    情感词库管理类

    负责：
    1. 从 nlp/data/sentiment_lexicon.json 加载词库
    2. 提供正面/负面词查询和权重计算
    3. 根据已有评分的评论自动学习新词，扩充词库
    4. 保存扩充后的词库到文件

    Example:
        >>> lexicon = SentimentLexicon()
        >>> lexicon.get_weight('震撼')
        2.0
        >>> lexicon.learn_from_comment('这个景点太坑了', rating=1.0)
        >>> lexicon.save()
    """

    def __init__(self, lexicon_path: str = None):
        self.lexicon_path = lexicon_path or get_lexicon_path()
        self.pos_words: Dict[str, float] = {}
        self.neg_words: Dict[str, float] = {}
        self.intensifiers: Dict[str, float] = {}
        self.stop_words: set = set()
        self._load()

    def _load(self):
        """从JSON文件加载词库"""
        if not os.path.exists(self.lexicon_path):
            print(f"[utils] 词库文件不存在，使用默认空词库: {self.lexicon_path}")
            return

        with open(self.lexicon_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        self.pos_words = data.get('positive_words', {})
        self.neg_words = data.get('negative_words', {})
        self.intensifiers = data.get('intensifiers', {})
        self.stop_words = set(data.get('stop_words', []))

        print(f"[utils] 词库加载完成: "
              f"{len(self.pos_words)}个正面词, "
              f"{len(self.neg_words)}个负面词, "
              f"{len(self.intensifiers)}个程度副词, "
              f"{len(self.stop_words)}个停用词")

    def save(self, output_path: str = None):
        """保存词库到JSON文件"""
        save_path = output_path or self.lexicon_path

        data = {
            'meta': {
                'version': '1.0',
                'description': '旅游评论情感词库 - 用于自动评分计算',
                'last_updated': '2025-01-01',
                'pos_count': len(self.pos_words),
                'neg_count': len(self.neg_words),
            },
            'positive_words': dict(sorted(self.pos_words.items(), key=lambda x: -x[1])),
            'negative_words': dict(sorted(self.neg_words.items(), key=lambda x: x[1])),
            'intensifiers': dict(sorted(self.intensifiers.items(), key=lambda x: -x[1])),
            'stop_words': sorted(self.stop_words),
        }

        with open(save_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        print(f"[utils] 词库已保存: {save_path}")
        return save_path

    def get_pos_weight(self, word: str) -> float:
        """获取正面词权重（不存在返回0）"""
        return self.pos_words.get(word, 0.0)

    def get_neg_weight(self, word: str) -> float:
        """获取负面词权重（不存在返回0）"""
        return self.neg_words.get(word, 0.0)

    def is_known(self, word: str) -> bool:
        """判断词是否已在词库中"""
        return word in self.pos_words or word in self.neg_words

    def add_pos_word(self, word: str, weight: float):
        """添加正面词"""
        self.pos_words[word] = weight

    def add_neg_word(self, word: str, weight: float):
        """添加负面词"""
        self.neg_words[word] = weight

    # -------------------- 词库自动学习 --------------------

    def learn_from_comments(self, comments: List[Dict], min_freq: int = 2):
        """
        从批量评论中学习新词，扩充情感词库

        流程：
        1. 对每条评论进行jieba分词
        2. 统计每个词在好评（rating>=4）和差评（rating<=2）中的出现频率
        3. 高频正面词 → 加入正面词库（若不在词库中）
        4. 高频负面词 → 加入负面词库（若不在词库中）
        5. 更新后的词库自动保存

        Args:
            comments: 评论列表（需包含 content/text 和 rating 字段）
            min_freq: 最小出现频率（低于此值不纳入）
        """
        from collections import defaultdict

        pos_freq = Counter()   # 好评中的词频
        neg_freq = Counter()   # 差评中的词频
        total_pos = 0
        total_neg = 0
        new_words = []

        for comment in comments:
            content = get_content(comment)
            rating = get_rating(comment)
            if not content or rating <= 0:
                continue

            tokens = tokenize(content, stop_words=True)

            if rating >= 4.0:
                pos_freq.update(tokens)
                total_pos += 1
            elif rating <= 2.0:
                neg_freq.update(tokens)
                total_neg += 1

        if total_pos == 0 and total_neg == 0:
            print("[utils] 词库学习: 无有效评分数据")
            return

        # 计算情感倾向分数
        # 倾向分 = (pos_freq/total_pos - neg_freq/total_neg) 归一化
        all_words = set(pos_freq.keys()) | set(neg_freq.keys())

        for word in all_words:
            if self.is_known(word):
                continue
            
            pf = pos_freq.get(word, 0)
            nf = neg_freq.get(word, 0)
            total_freq = pf + nf

            if total_freq < min_freq:
                continue

            # 好评率 = 出现在好评中的次数 / 总评论数
            pos_ratio = pf / total_pos if total_pos > 0 else 0
            neg_ratio = nf / total_neg if total_neg > 0 else 0

            if pos_ratio > 0 and neg_ratio == 0:
                # 只出现在好评中 → 正面词
                weight = min(1.0, 0.3 + pos_ratio * 0.5)
                self.add_pos_word(word, round(weight, 2))
                new_words.append(f'[正面] {word}({round(weight, 2)})')
            elif neg_ratio > 0 and pos_ratio == 0:
                # 只出现在差评中 → 负面词
                weight = max(-1.0, -0.3 - neg_ratio * 0.5)
                self.add_neg_word(word, round(weight, 2))
                new_words.append(f'[负面] {word}({round(weight, 2)})')
            elif pos_ratio > neg_ratio * 2:
                # 好评明显多于差评 → 正面词（弱权重）
                weight = min(0.8, 0.2 + (pos_ratio - neg_ratio) * 0.3)
                self.add_pos_word(word, round(weight, 2))
                new_words.append(f'[正面] {word}({round(weight, 2)})')
            elif neg_ratio > pos_ratio * 2:
                # 差评明显多于好评 → 负面词（弱权重）
                weight = max(-0.8, -0.2 - (neg_ratio - pos_ratio) * 0.3)
                self.add_neg_word(word, round(weight, 2))
                new_words.append(f'[负面] {word}({round(weight, 2)})')

        if new_words:
            print(f"[utils] 词库学习: 新增 {len(new_words)} 个词")
            for w in new_words[:20]:
                print(f"  {w}")
            if len(new_words) > 20:
                print(f"  ... 还有 {len(new_words) - 20} 个")
            self.save()
        else:
            print("[utils] 词库学习: 无新词可学习")

    def learn_from_comment(self, content: str, rating: float):
        """
        从单条评论中学习新词

        Args:
            content: 评论文本
            rating: 评分（1-5分）
        """
        tokens = tokenize(content, stop_words=True)
        new_words = []

        for word in tokens:
            if self.is_known(word) or len(word) <= 1:
                continue

            if rating >= 4.0:
                self.add_pos_word(word, 0.5)
                new_words.append(f'[正面] {word}(0.5)')
            elif rating <= 2.0:
                self.add_neg_word(word, -0.5)
                new_words.append(f'[负面] {word}(-0.5)')

        if new_words:
            print(f"[utils] 单条学习: 新增 {len(new_words)} 个词")
            for w in new_words:
                print(f"  {w}")
            self.save()


# ==================== 全局词库实例 ====================

_lexicon_instance = None


def get_lexicon() -> SentimentLexicon:
    """获取全局词库单例"""
    global _lexicon_instance
    if _lexicon_instance is None:
        _lexicon_instance = SentimentLexicon()
    return _lexicon_instance


# ==================== 数据加载 ====================

def load_comments_from_json(filepath: str) -> List[Dict]:
    """从JSON文件加载评论数据"""
    if not os.path.exists(filepath):
        print(f"[utils] 文件不存在: {filepath}")
        return []
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)


def load_comments_from_csv(filepath: str) -> List[Dict]:
    """从CSV文件加载评论数据"""
    if not os.path.exists(filepath):
        print(f"[utils] 文件不存在: {filepath}")
        return []
    comments = []
    with open(filepath, 'r', encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        for row in reader:
            if 'rating' in row and row['rating']:
                row['rating'] = float(row['rating'])
            comments.append(row)
    return comments


def load_default_comments() -> List[Dict]:
    """加载默认的评论数据"""
    json_path = os.path.join(get_crawler_data_dir(), "ctrip_poi_75595_comments.json")
    return load_comments_from_json(json_path)


# ==================== 统一字段名 ====================

CONTENT_FIELD_ALIASES = ['content', 'text', 'comment', 'review']


def get_content(comment: Dict) -> str:
    """从评论字典中提取文本内容（兼容 content/text 字段名）"""
    for field in CONTENT_FIELD_ALIASES:
        if field in comment and comment[field]:
            return str(comment[field]).strip()
    return ''


def get_rating(comment: Dict) -> float:
    """从评论字典中提取评分"""
    val = comment.get('rating', 0)
    try:
        return float(val)
    except (ValueError, TypeError):
        return 0.0


# ==================== 基于jieba的分词与关键词提取 ====================

def tokenize(text: str, cut_all: bool = False, stop_words: bool = True) -> List[str]:
    """
    使用jieba对中文文本进行分词

    流程：
    1. jieba精确模式/全模式分词
    2. 过滤停用词和单字
    3. 过滤纯标点符号

    Args:
        text: 输入文本
        cut_all: 是否使用全模式（默认精确模式）
        stop_words: 是否过滤停用词

    Returns:
        词列表
    """
    if not text:
        return []

    lexicon = get_lexicon()

    if cut_all:
        tokens = jieba.lcut(text, cut_all=True)
    else:
        tokens = jieba.lcut(text)

    result = []
    for token in tokens:
        token = token.strip()
        if not token:
            continue
        if len(token) <= 1:
            continue
        if stop_words and token in lexicon.stop_words:
            continue
        # 过滤纯标点
        if re.match(r'^[\s,\.!\?，。！？、；：""''（）【】《》\+\-=\~\`@#\$%\^&\*\(\)\[\]\{\}]+$', token):
            continue
        result.append(token)

    return result


def extract_keywords(comments: List[Dict], top_n: int = 50, with_weight: bool = False) -> List:
    """
    使用jieba TF-IDF算法提取关键词

    Args:
        comments: 评论列表
        top_n: 返回前N个关键词
        with_weight: 是否返回权重

    Returns:
        with_weight=False: 关键词列表
        with_weight=True: [(词, 权重), ...]
    """
    all_text = ' '.join([get_content(c) for c in comments if get_content(c)])
    if not all_text:
        return []

    return jieba.analyse.extract_tags(all_text, topK=top_n, withWeight=with_weight)


def extract_keywords_from_text(text: str, top_n: int = 20, with_weight: bool = False) -> List:
    """从单段文本中提取关键词"""
    if not text:
        return []
    return jieba.analyse.extract_tags(text, topK=top_n, withWeight=with_weight)


def text_segmentation(text: str) -> Dict:
    """
    对文本进行完整的分词分析

    Args:
        text: 输入文本

    Returns:
        {
            'tokens': [...],
            'words_with_pos': [(词, 词性), ...],
            'keyword_tags': [...],
        }
    """
    if not text:
        return {'tokens': [], 'words_with_pos': [], 'keyword_tags': []}

    lexicon = get_lexicon()
    tokens = tokenize(text)
    words_with_pos = pseg.lcut(text)
    filtered_pos = [(w.word, w.flag) for w in words_with_pos
                    if len(w.word) > 1 and w.word not in lexicon.stop_words]
    keyword_tags = extract_keywords_from_text(text, top_n=10)

    return {
        'tokens': tokens,
        'words_with_pos': filtered_pos,
        'keyword_tags': keyword_tags,
    }


# ==================== 自动评分计算 ====================

def auto_calculate_rating(content: str) -> Tuple[float, Dict]:
    """
    根据评论内容自动计算评分（1-5分）

    流程：
    1. 从基准分3.0开始
    2. 从词库加载正面/负面词，长词优先匹配
    3. 结合程度副词加权
    4. 使用区间重叠检测，避免子串重复匹配
    5. 限制结果在1.0-5.0范围

    Args:
        content: 评论文本

    Returns:
        (rating, details)
        - rating: 1.0 - 5.0
        - details: {
            'raw_score': 原始加权分数,
            'pos_count': 正面词数量,
            'neg_count': 负面词数量,
            'found_words': 匹配到的情感词列表,
            'unknown_tokens': 词库中未出现的词,
        }
    """
    if not content:
        return 3.0, {'raw_score': 3.0, 'pos_count': 0, 'neg_count': 0,
                     'found_words': [], 'unknown_tokens': []}

    lexicon = get_lexicon()
    score = 3.0
    pos_count = 0
    neg_count = 0
    found_words = []

    sorted_pos = sorted(lexicon.pos_words.items(), key=lambda x: -len(x[0]))
    sorted_neg = sorted(lexicon.neg_words.items(), key=lambda x: -len(x[0]))

    matched_spans = set()

    def _overlaps(s, e):
        return any(s < me and e > ms for ms, me in matched_spans)

    def _apply_wordlist(wordlist, is_positive):
        nonlocal score, pos_count, neg_count
        for word, weight in wordlist:
            start = 0
            while True:
                idx = content.find(word, start)
                if idx == -1:
                    break
                end = idx + len(word)
                if not _overlaps(idx, end):
                    matched_spans.add((idx, end))
                    prefix = content[max(0, idx - 3):idx]
                    multiplier = 1.0
                    for adv, adv_weight in lexicon.intensifiers.items():
                        if adv in prefix:
                            multiplier = adv_weight
                            break
                    contrib = weight * multiplier
                    score += contrib
                    if is_positive:
                        pos_count += 1
                    else:
                        neg_count += 1
                    found_words.append(f'{word}({contrib:+.1f})')
                start = end

    _apply_wordlist(sorted_pos, True)
    _apply_wordlist(sorted_neg, False)

    rating = max(1.0, min(5.0, score))

    # 提取词库中未出现的词
    all_tokens = tokenize(content)
    unknown_tokens = [t for t in all_tokens if not lexicon.is_known(t)]

    details = {
        'raw_score': round(score, 2),
        'pos_count': pos_count,
        'neg_count': neg_count,
        'found_words': found_words[:10],
        'unknown_tokens': unknown_tokens[:10],
    }

    return round(rating, 1), details


def batch_auto_calculate_ratings(comments: List[Dict]) -> List[Dict]:
    """
    批量自动计算评分

    流程：
    1. 遍历每条评论
    2. 如果已有有效rating（>0），保留原值
    3. 否则用 auto_calculate_rating 自动计算
    4. 补充 auto_rating / auto_rating_detail 字段

    Args:
        comments: 评论列表

    Returns:
        补充了自动评分字段的评论列表
    """
    for comment in comments:
        content = get_content(comment)
        original_rating = get_rating(comment)
        auto_rating, detail = auto_calculate_rating(content)
        comment['auto_rating'] = auto_rating
        comment['auto_rating_detail'] = detail
        if original_rating <= 0:
            comment['rating'] = auto_rating
    return comments


# ==================== 统计工具 ====================

def compute_rating_distribution(comments: List[Dict]) -> Dict[float, int]:
    """计算评分分布"""
    dist = Counter()
    for c in comments:
        r = get_rating(c)
        if r > 0:
            dist[r] += 1
    return dict(sorted(dist.items()))


def compute_sentiment_distribution(comments: List[Dict]) -> Dict[str, int]:
    """计算情感分布"""
    dist = Counter()
    for c in comments:
        r = get_rating(c)
        if r >= 4.0:
            dist['positive'] += 1
        elif r >= 3.0:
            dist['neutral'] += 1
        else:
            dist['negative'] += 1
    return dict(dist)


def print_statistics(comments: List[Dict]):
    """打印评论统计信息"""
    if not comments:
        print("[utils] 无数据")
        return

    ratings = [get_rating(c) for c in comments if get_rating(c) > 0]

    print(f"总评论数: {len(comments)}")
    if ratings:
        print(f"平均评分: {sum(ratings) / len(ratings):.2f}")
        print(f"最高评分: {max(ratings)}")
        print(f"最低评分: {min(ratings)}")
    else:
        print("无评分数据")

    print("\n评分分布:")
    for score, count in compute_rating_distribution(comments).items():
        bar = "█" * max(1, count // 5)
        print(f"  {score}分: {count}条 {bar}")

    print("\n情感分布:")
    for label in ['positive', 'neutral', 'negative']:
        count = compute_sentiment_distribution(comments).get(label, 0)
        pct = count / len(comments) * 100
        bar = "█" * max(1, count // 5)
        print(f"  {label}: {count}条 ({pct:.1f}%) {bar}")


# ==================== 词库学习入口 ====================

def learn_lexicon_from_comments(comments: List[Dict] = None, min_freq: int = 2):
    """
    从评论数据学习扩充词库（外部调用入口）

    Args:
        comments: 评论列表，默认加载所有可用数据
        min_freq: 最小出现频率

    Example:
        >>> learn_lexicon_from_comments()
        从真实评论+模拟评论中学习新词，自动更新词库文件
    """
    if comments is None:
        # 加载所有可用数据
        all_comments = []
        real = load_default_comments()
        if real:
            all_comments.extend(real)
        mock_path = os.path.join(get_crawler_data_dir(), "mock_comments_100.json")
        mock = load_comments_from_json(mock_path)
        if mock:
            all_comments.extend(mock)
        comments = all_comments

    lexicon = get_lexicon()
    lexicon.learn_from_comments(comments, min_freq=min_freq)
    return lexicon


# -------------------- 测试入口 --------------------

if __name__ == "__main__":
    print("=" * 50)
    print("utils.py 测试")
    print("=" * 50)

    # 1. 词库加载
    print("\n=== 1. 词库加载 ===")
    lexicon = get_lexicon()

    # 2. 分词测试
    print("\n=== 2. jieba分词 ===")
    text = "故宫博物院真的很壮观，导游讲解非常详细，但人太多了有点拥挤"
    print(f"原文: {text}")
    print(f"分词: {tokenize(text)}")

    # 3. 自动评分
    print("\n=== 3. 自动评分 ===")
    cases = [
        "非常震撼！太棒了，不虚此行",
        "很一般，人太多了，有点失望",
        "太差了，完全是浪费时间，千万别去",
        "讲解很详细，导游很耐心，收获很大",
    ]
    for text in cases:
        rating, detail = auto_calculate_rating(text)
        print(f"  [{rating}分] {text}")
        print(f"    匹配: {detail['found_words']}")
        print(f"    未收录: {detail['unknown_tokens']}")

    # 4. 词库自动学习
    print("\n=== 4. 词库自动学习 ===")
    from generate_mock_data import generate_mock_comments
    mock_comments = generate_mock_comments(pos_count=50, neg_count=50)
    learn_lexicon_from_comments(mock_comments, min_freq=2)

    # 5. 学习后再次评分
    print("\n=== 5. 学习后评分效果对比 ===")
    for text in cases:
        rating, detail = auto_calculate_rating(text)
        print(f"  [{rating}分] {text}")
        print(f"    匹配: {detail['found_words']}")

    # 6. 数据加载 + 关键词
    print("\n=== 6. 数据加载 & 关键词 ===")
    real_comments = load_default_comments()
    print(f"真实数据: {len(real_comments)} 条")
    if real_comments:
        kw = extract_keywords(real_comments, top_n=10)
        print(f"关键词: {kw}")
