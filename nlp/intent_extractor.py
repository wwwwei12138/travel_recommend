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

from utils import get_content, get_rating, tokenize, get_lexicon as get_sentiment_lexicon
from utils import load_default_comments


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
            print(f"[intent_extractor] 词库文件不存在: {self.lexicon_path}")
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
        print(f"[intent_extractor] 意图词库加载完成: "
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
        print(f"[intent_extractor] 意图词库已保存: {save_path} ({total}个关键词)")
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
            print(f"[intent_extractor] 意图词库学习: 新增 {len(new_words)} 个词")
            for w in new_words[:20]:
                print(f"  {w}")
            if len(new_words) > 20:
                print(f"  ... 还有 {len(new_words) - 20} 个")
            self.save()
        else:
            print("[intent_extractor] 意图词库学习: 无新词可学习")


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
            from utils import load_comments_from_json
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


def print_intent_statistics(comments: List[Dict]):
    """打印意图分布统计"""
    dist = compute_intent_distribution(comments)
    total = len(comments)

    print(f"\n意图分布（共{total}条评论）:")
    for cat_name, count in sorted(dist.items(), key=lambda x: -x[1]):
        pct = count / total * 100
        bar = "█" * max(1, count // 3)
        print(f"  {cat_name}: {count}条 ({pct:.1f}%) {bar}")


# ==================== 测试入口 ====================

if __name__ == "__main__":
    print("=" * 50)
    print("intent_extractor.py 测试")
    print("=" * 50)

    # 1. 加载词库
    print("\n=== 1. 意图词库加载 ===")
    lexicon = get_intent_lexicon()
    for cat_id, cat_info in lexicon.categories.items():
        print(f"  {cat_id}: {cat_info['name']} ({len(cat_info['keywords'])}个关键词)")

    # 2. 单条意图提取
    print("\n=== 2. 意图提取测试 ===")
    test_cases = [
        "人少景美，适合亲子游",
        "避暑胜地，夏天去很凉快",
        "历史底蕴深厚，古迹很多",
        "徒步登山，风景绝了",
        "秋天看红叶，特别漂亮",
        "情侣约会好去处，很浪漫",
        "故宫真的很壮观，讲解很详细",
        "夏天太热了，人太多挤死了",
        "带孩子去的，孩子玩得很开心",
    ]
    for text in test_cases:
        intents = extract_intent(text)
        main = max(intents, key=intents.get) if intents else '无'
        main_name = lexicon.get_category_name(main) if main != '无' else '无'
        print(f"  [{main_name}] {text}")
        print(f"    意图: {intents}")

    # 3. 批量提取
    print("\n=== 3. 批量意图提取 ===")
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "tests"))
    from tests.generate_mock_data import generate_mock_comments
    comments = generate_mock_comments(pos_count=50, neg_count=50)
    comments = batch_extract_intents(comments)
    print_intent_statistics(comments)

    # 4. 词库自动学习
    print("\n=== 4. 意图词库自动学习 ===")
    learn_intent_lexicon(comments, min_freq=2)

    # 5. 学习后再测试
    print("\n=== 5. 学习后效果 ===")
    for text in test_cases[:5]:
        intents = extract_intent(text)
        main = max(intents, key=intents.get)
        main_name = lexicon.get_category_name(main)
        print(f"  [{main_name}] {text}")
        print(f"    意图: {intents}")

    # 6. 真实数据
    print("\n=== 6. 真实评论意图分析 ===")
    real = load_default_comments()
    if real:
        real = batch_extract_intents(real[:50])
        print_intent_statistics(real)
