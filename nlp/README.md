
基于情感词库和意图词库的轻量级 NLP 模块，无需训练模型即可使用。

## 目录结构

```
nlp/
├── __init__.py               # 模块入口
├── recommender.py            # 统一对外接口
├── utils.py                  # 工具函数（分词、自动评分、词库学习）
├── intent_extractor.py       # 意图提取（7个分类）
├── sentiment_analyzer.py     # 情感分析（positive / neutral / negative）
├── text_matcher.py           # 文本匹配（综合评分排序）
├── data/
│   ├── sentiment_lexicon.json    # 情感词库
│   └── intent_lexicon.json       # 意图词库（7个分类）
├── tests/
│   └── test_all.py           # 统一测试脚本
└── crawler/                  # 携程评论爬虫
```

## 快速开始

```python
>>> from nlp import recommend, analyze_single, get_statistics

# 准备评论数据
>>> comments = [
...     {"content": "故宫很壮观，讲解非常详细", "rating": 5.0, "user_name": "张三", "date": "2025-01-01"},
...     {"content": "人太多了，体验很差", "rating": 1.5, "user_name": "李四", "date": "2025-01-02"},
... ]

# 推荐
>>> result = recommend(comments, "人少景美的亲子游", top_n=3)

# 单条分析
>>> single = analyze_single("故宫很壮观，讲解非常详细")

# 统计
>>> stats = get_statistics(comments)
```

---

## 1. recommend() — 核心推荐接口

根据用户查询文本，从评论列表中匹配最相关的内容，按综合评分排序后返回。

### 函数签名

```python
def recommend(
    comments,           # List[Dict]  - 评论列表（必填）
    query,              # str         - 用户查询文本（必填）
    top_n=10,           # int         - 返回前 N 条（可选，默认 10）
    min_rating=None,    # float       - 最低评分过滤（可选，如 4.0）
    sentiment_filter=None, # str      - 情感过滤（可选，"positive"/"negative"/"neutral"）
    intent_filter=None, # str         - 意图过滤（可选，见下方意图分类 ID）
) -> Dict
```

### 参数说明

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| comments | List[Dict] | 是 | - | 评论数据列表，每条必须包含 content 字段 |
| query | str | 是 | - | 用户输入的查询文本，如"人少景美的亲子游" |
| top_n | int | 否 | 10 | 返回结果数量上限 |
| min_rating | float | 否 | None | 最低评分过滤，如 4.0 表示只返回 4 分以上的评论 |
| sentiment_filter | str | 否 | None | 情感倾向过滤："positive" / "negative" / "neutral" |
| intent_filter | str | 否 | None | 意图分类过滤，可用值见下方意图分类 ID |

### 返回结构

```json
{
  "success": true,
  "query": "人少景美的亲子游",
  "query_analysis": {
    "main_intent": "人群",
    "intents": {"audience": 1.0, "scenery": 0.8},
    "keywords": ["亲子", "人少", "景美"],
    "preferred_sentiment": "positive"
  },
  "total_comments": 100,
  "matched_count": 5,
  "results": [
    {
      "rank": 1,
      "content": "建议早点去，人少的时候体验更好",
      "rating": 4.5,
      "sentiment": "positive",
      "sentiment_score": 0.75,
      "main_intent": "人流",
      "intent_scores": {"crowd": 2.2, "activity": 0.3},
      "match_score": 0.85,
      "match_detail": {
        "intent_score": 1.0,
        "sentiment_score": 0.5,
        "keyword_score": 0.6,
        "matched_keywords": ["人少"]
      },
      "reason": "与您关注的「人流」相关，包含您提到的「人少」，整体评价积极，评分4.5分",
      "user_name": "张三",
      "date": "2025-01-01"
    }
  ],
  "statistics": {
    "positive_count": 50,
    "negative_count": 48,
    "neutral_count": 2,
    "avg_rating": 3.05
  },
  "elapsed_ms": 12.5
}
```

### 调用示例

```python
# 基础推荐
result = recommend(comments, "人少景美的亲子游")

# 只取前 5 条
result = recommend(comments, "历史古迹", top_n=5)

# 只推荐 4 分以上的好评
result = recommend(comments, "讲解详细", min_rating=4.0)

# 只推荐正面评价
result = recommend(comments, "避暑凉快", sentiment_filter="positive")

# 只推荐与文化相关的评论
result = recommend(comments, "历史古迹", intent_filter="culture")

# 组合过滤：4 分以上的正面评价，且与人流相关
result = recommend(
    comments,
    "人少景美",
    min_rating=4.0,
    sentiment_filter="positive",
    intent_filter="crowd"
)

# 空数据处理
result = recommend([], "测试")
# {"success": false, "error": "评论列表为空", "elapsed_ms": 0}
```

---

## 2. analyze_single() — 单条分析接口

分析单条评论的**情感极性**、**意图分类**和**关键词**。

### 函数签名

```python
def analyze_single(
    content,        # str   - 评论文本（必填）
    rating=None,    # float - 已有评分，1-5 分（可选，不传则自动计算）
) -> Dict
```

### 参数说明

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| content | str | 是 | - | 单条评论的文字内容 |
| rating | float | 否 | None | 已知的评分（1.0-5.0），如果不提供则根据文本自动计算 |

### 返回结构

```json
{
  "success": true,
  "content": "故宫很壮观，讲解非常详细",
  "rating": 5.0,
  "auto_rating": 4.8,
  "sentiment_analysis": {
    "sentiment": "positive",
    "sentiment_score": 0.75,
    "confidence": "high"
  },
  "intent_analysis": {
    "main_intent": "文化",
    "all_intents": {"culture": 2.0, "scenery": 0.5}
  },
  "keywords": ["故宫", "讲解", "壮观", "详细", "非常"]
}
```

### 字段说明

| 字段 | 说明 |
|------|------|
| content | 原始评论文本（截取前 200 字） |
| rating | 最终使用的评分（优先使用传入的 rating，否则用自动计算的） |
| auto_rating | 基于情感词库自动计算的评分 |
| sentiment_analysis.sentiment | 情感极性：positive / neutral / negative |
| sentiment_analysis.sentiment_score | 情感分数，-1.0（最负面）到 1.0（最正面） |
| sentiment_analysis.confidence | 置信度：high / medium / low |
| intent_analysis.main_intent | 主要意图的中文名称 |
| intent_analysis.all_intents | 所有匹配到的意图及得分 |
| keywords | 基于 TF-IDF 提取的前 10 个关键词 |

### 调用示例

```python
# 自动评分
result = analyze_single("故宫很壮观，讲解非常详细")
# sentiment: positive, intent: 文化

# 带已有评分（会先使用已有评分）
result = analyze_single("还行吧，一般般", rating=3.0)
# sentiment: neutral

# 负面评论
result = analyze_single("太差了，完全是浪费时间，千万别去")
# sentiment: negative

# 空文本
result = analyze_single("")
# {"success": false, "error": "内容为空"}
```

---

## 3. get_statistics() — 统计接口

统计整个评论数据集的评分分布、情感分布、意图分布和关键词。

### 函数签名

```python
def get_statistics(
    comments,       # List[Dict] - 评论列表（必填）
) -> Dict
```

### 参数说明

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| comments | List[Dict] | 是 | - | 评论数据列表 |

### 返回结构

```json
{
  "total": 100,
  "avg_rating": 3.05,
  "rating_distribution": {
    "1.0": 7,
    "2.0": 38,
    "3.0": 5,
    "4.0": 20,
    "5.0": 30
  },
  "sentiment_distribution": {
    "positive": 50,
    "negative": 48,
    "neutral": 2
  },
  "intent_distribution": {
    "文化": 28,
    "人流": 22,
    "活动": 15,
    "风景": 12,
    "季节": 10,
    "气候": 8,
    "人群": 5
  },
  "top_keywords": ["故宫", "导游", "讲解", "人太多", "体验"]
}
```

### 调用示例

```python
# 基础统计
stats = get_statistics(comments)
print(f"总数: {stats['total']}, 平均分: {stats['avg_rating']}")

# 查看热门话题
print("热门关键词:", stats['top_keywords'][:5])

# 查看情感比例
sd = stats['sentiment_distribution']
total = sum(sd.values())
for k, v in sd.items():
    print(f"{k}: {v}条 ({v/total*100:.1f}%)")

# 空数据
stats = get_statistics([])
# {"total": 0}
```

---

## 4. analyze_comments() — 批量全流程分析

对评论列表执行完整的分析流程（自动评分 -> 意图提取 -> 情感分析），为每条评论补充分析字段。

### 函数签名

```python
def analyze_comments(
    comments,       # List[Dict] - 评论列表（必填）
) -> List[Dict]
```

### 参数说明

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| comments | List[Dict] | 是 | - | 评论数据列表 |

### 返回补充的字段

每条原始评论会额外增加以下字段：

| 字段 | 类型 | 说明 |
|------|------|------|
| auto_rating | float | 自动计算的评分（1.0-5.0） |
| auto_rating_detail | Dict | 自动评分详情（匹配到的情感词等） |
| intent_scores | Dict | 各意图分类得分，如 {"culture": 2.0, "scenery": 0.5} |
| main_intent | str | 主要意图 ID |
| main_intent_name | str | 主要意图中文名称 |
| sentiment_analysis | Dict | 情感分析结果（sentiment / sentiment_score / confidence） |

### 调用示例

```python
# 全流程分析
analyzed = analyze_comments(comments)

# 查看第一条评论的分析结果
c = analyzed[0]
print(c['auto_rating'])        # 4.5
print(c['main_intent_name'])   # "文化"
print(c['sentiment_analysis']) # {"sentiment": "positive", ...}

# 分析后可以直接传给 recommend（避免重复分析）
result = recommend(analyzed, "人少景美的亲子游")
```

---

## 意图分类体系

| 分类 ID | 名称 | 说明 | 示例关键词 |
|---------|------|------|------------|
| culture | 文化 | 历史古迹、人文讲解 | 故宫、历史、古迹、讲解、博物馆 |
| crowd | 人流 | 拥挤程度、排队情况 | 人少、安静、拥挤、排队、人山人海 |
| scenery | 风景 | 自然风光、建筑特色 | 风景、山水、建筑、拍照、红墙黄瓦 |
| activity | 活动 | 游玩项目、体验活动 | 徒步、爬山、露营、漂流、体验 |
| season | 季节 | 时令景色、季节推荐 | 春天、赏花、红叶、雪景、银杏 |
| audience | 人群 | 适合什么人群 | 亲子、情侣、家庭、老人、带娃 |
| climate | 气候 | 天气温度、体感 | 凉快、避暑、温暖、舒适、降温 |

## 匹配评分策略

综合评分由三个维度加权计算：

```
综合评分 = 0.4 * 意图匹配度 + 0.3 * 情感匹配度 + 0.3 * 关键词匹配度
```

| 维度 | 权重 | 评分逻辑 |
|------|------|----------|
| 意图匹配度 | 40% | 主要意图匹配=1.0，有部分匹配=0.7，无匹配=0.3 |
| 情感匹配度 | 30% | 情感一致=1.0，中性=0.5，相反=0.2 |
| 关键词匹配度 | 30% | 匹配关键词比例，每匹配一个加 0.2 |

## 数据格式规范

### 输入格式

评论列表中每条评论的格式要求：

```python
{
    "content": "故宫很壮观，讲解非常详细",   # str, 必填。也兼容 text/comment/review 字段名
    "rating": 5.0,                          # float, 选填。1.0-5.0，缺失则自动计算
    "user_name": "张三",                     # str, 选填
    "date": "2025-01-01",                   # str, 选填
}
```

### 输出格式

所有接口返回均为结构化 JSON，**无多余 print 输出**，可直接用于前端渲染。

---

## 词库与自动学习

### 词库位置

```
nlp/data/
├── sentiment_lexicon.json    # 情感词库
└── intent_lexicon.json       # 意图词库
```

### 自动学习

模块**初始化时自动触发**词库学习，无需手动操作。

```python
# 手动调用情感词库学习
from nlp.utils import learn_lexicon_from_comments
learn_lexicon_from_comments(comments, min_freq=2)

# 手动调用意图词库学习
from nlp.intent_extractor import learn_intent_lexicon
learn_intent_lexicon(comments, min_freq=2)
```

词库为 JSON 格式，可直接手动编辑维护，保存后下次自动加载。

### 词库结构示例

```json
{
  "meta": {
    "version": "1.0",
    "pos_count": 86,
    "neg_count": 85
  },
  "positive_words": {
    "震撼": 2.0,
    "详细": 0.8,
    "专业": 1.0
  },
  "negative_words": {
    "太差": -2.0,
    "拥挤": -0.8
  }
}
```

---

## 静默模式 / 调试模式

### 默认行为（静默）

所有接口**不输出任何 print**，只返回 JSON 结果。

### 开启调试日志

```bash
# Windows
set NLP_VERBOSE=1
python your_script.py

# Linux / Mac
export NLP_VERBOSE=1
python your_script.py
```

开启后会在控制台显示：
- 词库加载/学习日志
- 查询分析过程
- 批量处理进度

---

## 测试

```bash
# 运行全部测试（简洁模式）
python -m nlp.tests.test_all

# 详细模式（显示每条测试结果）
python -m nlp.tests.test_all --verbose

# 指定生成的模拟评论数量
python -m nlp.tests.test_all --pos 30 --neg 30

# 单独测试某个模块
python -m nlp.tests.test_all --module recommender
python -m nlp.tests.test_all --module utils
python -m nlp.tests.test_all --module sentiment
python -m nlp.tests.test_all --module intent
python -m nlp.tests.test_all --module matcher
```

测试覆盖：

| 模块 | 测试内容 |
|------|----------|
| 工具模块 | 分词、自动评分、关键词提取、空值处理 |
| 情感分析 | 正面/中性/负面判断、批量处理 |
| 意图提取 | 各分类识别、空文本处理、批量处理 |
| 文本匹配 | 查询分析、评分排序、推荐理由生成 |
| 推荐器 | 全流程串联、过滤参数、空数据处理、统计 |
