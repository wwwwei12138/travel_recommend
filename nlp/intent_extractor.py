"""
意图提取器
负责从评论中提取用户关注的方面（意图类别）

词库外置于 nlp/data/intent_lexicon.json
支持自动学习新词扩充词库
"""

import json
import os
import re
from typing import List, Dict, Optional, Tuple
from collections import Counter

import jieba

from .utils import get_content, get_rating, tokenize, get_lexicon as get_sentiment_lexicon
from .utils import load_default_comments


# ==================== 日志控制 ====================

_VERBOSE = os.environ.get('NLP_VERBOSE', '0') == '1'


def _log(*args, **kwargs):
    if _VERBOSE:
        print(*args, **kwargs)


# ==================== 路径配置 ====================

def get_intent_lexicon_path() -> str:
    """获取意图词库路径"""
    return os.path.join(os.path.dirname(__file__), "data", "intent_lexicon.json")


# ==================== 意图词库管理 ====================

class IntentLexicon:
    """
    意图分类词库管理类

    负责：
    1. 从 nlp/data/intent_lexicon.json 加载分类词库
    2. 根据评论内容匹配意图类别
    3. 自动学习新词扩充词库

    分类体系：
    - climate: 气候（凉快、避暑、温暖...）
    - crowd: 人流（人少、安静、小众...）
    - scenery: 风景（山水、海边、湖泊...）
    - culture: 文化（历史、古迹、古镇...）
    - activity: 活动（徒步、爬山、露营...）
    - season: 季节（春天、赏花、看雪...）
    - audience: 人群（亲子、情侣、家庭...）
    """

    def __init__(self, lexicon_path: str = None):
        self.lexicon_path = lexicon_path or get_intent_lexicon_path()
        self.categories: Dict[str, Dict] = {}
        self._load()

    def _load(self):
        if not os.path.exists(self.lexicon_path):
            _log(f"[intent_extractor] 词库文件不存在: {self.lexicon_path}")
            return

        with open(self.lexicon_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        self.meta = data.get('meta', {})
        self.categories = {}
        for cat_id, cat_info in data.items():
            if cat_id == 'meta':
                continue
            self.categories[cat_id] = {
                'name': cat_info.get('name', cat_id),
                'description': cat_info.get('description', ''),
                'keywords': cat_info.get('keywords', {}),
            }

        total_keywords = sum(len(c['keywords']) for c in self.categories.values())
        _log(f"[intent_extractor] 意图词库加载完成: "
              f"{len(self.categories)}个分类, {total_keywords}个关键词")

    def save(self, output_path: str = None):
        save_path = output_path or self.lexicon_path
        data = {
            'meta': {
                'version': '1.0',
                'description': '旅游评论意图分类词库',
                'last_updated': '2025-01-01',
                'categories': list(self.categories.keys()),
            }
        }
        for cat_id, cat_info in self.categories.items():
            data[cat_id] = {
                'name': cat_info['name'],
                'description': cat_info['description'],
                'keywords': dict(sorted(cat_info['keywords'].items(), key=lambda x: -x[1])),
            }
        with open(save_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        total = sum(len(c['keywords']) for c in self.categories.values())
        _log(f"[intent_extractor] 意图词库已保存: {save_path} ({total}个关键词)")
        return save_path

    def get_categories(self) -> List[str]:
        return list(self.categories.keys())

    def get_category_name(self, cat_id: str) -> str:
        cat = self.categories.get(cat_id)
        return cat['name'] if cat else cat_id

    def get_keywords(self, cat_id: str) -> Dict[str, float]:
        cat = self.categories.get(cat_id)
        return cat['keywords'] if cat else {}

    def is_known_word(self, cat_id: str, word: str) -> bool:
        cat = self.categories.get(cat_id)
        return cat and word in cat['keywords']

    def add_keyword(self, cat_id: str, word: str, weight: float = 0.5):
        if cat_id not in self.categories:
            self.categories[cat_id] = {
                'name': cat_id,
                'description': '',
                'keywords': {},
            }
        self.categories[cat_id]['keywords'][word] = round(weight, 2)

    # -------------------- 意图匹配 --------------------

    def extract_intent(self, content: str) -> Dict[str, float]:
        """
        从单条评论中提取意图

        流程：
        1. 遍历每个分类的关键词
        2. 检查内容中是否包含关键词，长词优先匹配
        3. 累计每个分类的得分（所有匹配词权重之和）
        4. 返回 {分类ID: 得分}

        Args:
            content: 评论文本

        Returns:
            {分类ID: 置信度分数}

        Example:
            >>> extract_intent("人少景美，适合亲子游")
            {'crowd': 1.0, 'audience': 0.8, 'scenery': 0.5}
        """
        if not content:
            return {}

        scores = {}

        for cat_id, cat_info in self.categories.items():
            keywords = cat_info['keywords']
            if not keywords:
                continue

            sorted_kw = sorted(keywords.items(), key=lambda x: -len(x[0]))
            score = 0.0
            matched_spans = set()

            def _overlaps(s, e):
                return any(s < me and e > ms for ms, me in matched_spans)

            for word, weight in sorted_kw:
                start = 0
                while True:
                    idx = content.find(word, start)
                    if idx == -1:
                        break
                    end = idx + len(word)
                    if not _overlaps(idx, end):
                        matched_spans.add((idx, end))
                        score += weight
                    start = end

            if score > 0:
                scores[cat_id] = round(score, 2)

        return scores

    def batch_extract_intents(self, comments: List[Dict]) -> List[Dict]:
        """
        批量提取意图

        Args:
            comments: 评论列表

        Returns:
            每条评论补充了 intent_scores 字段
        """
        for comment in comments:
            content = get_content(comment)
            intents = self.extract_intent(content)
            comment['intent_scores'] = intents
            if intents:
                main_intent = max(intents, key=intents.get)
                comment['main_intent'] = main_intent
                comment['main_intent_name'] = self.get_category_name(main_intent)
            else:
                comment['main_intent'] = None
                comment['main_intent_name'] = '未分类'
        return comments

    # -------------------- 自动学习 --------------------

    def learn_from_comments(self, comments: List[Dict], min_freq: int = 2):
        """
        从评论中自动学习新词，扩充意图词库

        流程：
        1. 对每条评论进行jieba分词
        2. 用现有词库匹配，找出已有分类标签
        3. 对未收录的词，统计它在各分类评论中的共现频率
        4. 高频共现词（占比>=60%）自动归入对应分类
        5. 保存更新后的词库文件

        Args:
            comments: 评论列表
            min_freq: 最小出现频率
        """
        word_cat_freq: Dict[str, Counter] = {}
        word_total_freq = Counter()

        for comment in comments:
            content = get_content(comment)
            if not content:
                continue

            intents = self.extract_intent(content)
            if not intents:
                continue

            main_cat = max(intents, key=intents.get)
            tokens = tokenize(content)
            unique_tokens = set(tokens)

            for word in unique_tokens:
                if len(word) <= 1:
                    continue
                if self.is_known_word(main_cat, word):
                    continue
                # 检查是否已在其他分类中
                is_known_elsewhere = any(
                    oc != main_cat and self.is_known_word(oc, word)
                    for oc in self.categories
                )
                if is_known_elsewhere:
                    continue

                if word not in word_cat_freq:
                    word_cat_freq[word] = Counter()
                word_cat_freq[word][main_cat] += 1
                word_total_freq[word] += 1

        new_words = []
        for word, total_freq in word_total_freq.most_common():
            if total_freq < min_freq:
                continue

            cat_counter = word_cat_freq[word]
            main_cat = max(cat_counter, key=cat_counter.get)
            main_count = cat_counter[main_cat]

            if main_count / total_freq >= 0.6:
                weight = min(0.8, max(0.3, total_freq / 20))
                self.add_keyword(main_cat, word, round(weight, 2))
                new_words.append(f'[{main_cat}] {word}({round(weight, 2)})')

        if new_words:
            _log(f"[intent_extractor] 意图词库学习: 新增 {len(new_words)} 个词")
            for w in new_words[:10]:
                _log(f"  {w}")
            if len(new_words) > 10:
                _log(f"  ... 还有 {len(new_words) - 10} 个")
            self.save()
        else:
            _log("[intent_extractor] 意图词库学习: 无新词可学习")


# ==================== 全局词库实例 ====================

_intent_lexicon_instance = None


def get_intent_lexicon() -> IntentLexicon:
    global _intent_lexicon_instance
    if _intent_lexicon_instance is None:
        _intent_lexicon_instance = IntentLexicon()
    return _intent_lexicon_instance


# ==================== 对外接口 ====================

def extract_intent(content: str) -> Dict[str, float]:
    """
    从文本中提取意图（对外接口）

    Args:
        content: 评论文本
    Returns:
        {分类ID: 得分}
    """
    lexicon = get_intent_lexicon()
    return lexicon.extract_intent(content)


def batch_extract_intents(comments: List[Dict]) -> List[Dict]:
    lexicon = get_intent_lexicon()
    return lexicon.batch_extract_intents(comments)


def learn_intent_lexicon(comments: List[Dict] = None, min_freq: int = 2):
    """
    学习扩充意图词库（对外接口）

    从评论数据中自动学习新词，按分类归纳

    Args:
        comments: 评论列表，默认加载所有可用数据
        min_freq: 最小出现频率
    """
    if comments is None:
        all_comments = []
        real = load_default_comments()
        if real:
            all_comments.extend(real)
        mock_path = os.path.join(
            os.path.dirname(__file__), "crawler", "data", "mock_comments_100.json"
        )
        if os.path.exists(mock_path):
            from .utils import load_comments_from_json
            mock = load_comments_from_json(mock_path)
            if mock:
                all_comments.extend(mock)
        comments = all_comments

    lexicon = get_intent_lexicon()
    lexicon.learn_from_comments(comments, min_freq=min_freq)
    return lexicon


# ==================== 统计工具 ====================

def compute_intent_distribution(comments: List[Dict]) -> Dict[str, int]:
    """计算意图分布"""
    dist = Counter()
    lexicon = get_intent_lexicon()
    for c in comments:
        scores = c.get('intent_scores', {})
        if scores:
            main = max(scores, key=scores.get)
            name = lexicon.get_category_name(main)
            dist[name] += 1
        else:
            dist['未分类'] += 1
    return dict(dist)
