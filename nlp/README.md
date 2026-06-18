# NLP 模块说明

这是旅游推荐系统的轻量级 NLP 模块，主要负责评论分析、意图识别、情感分析、关键词匹配和基于评论的推荐排序。当前默认使用本地 JSON 评论数据，后续可以通过仓库接口平滑替换为数据库读取。

## 目录结构

```text
nlp/
├── __init__.py
├── recommender.py          # 对外推荐、统计、单条分析入口
├── repository.py           # JSON/数据库可替换的数据访问接口
├── utils.py                # 数据加载、分词、关键词、自动评分、统计工具
├── intent_extractor.py     # 意图识别
├── sentiment_analyzer.py   # 情感分析
├── text_matcher.py         # 查询和评论匹配排序
├── data/
│   ├── intent_lexicon.json
│   ├── sentiment_lexicon.json
│   └── scenic_spots.json
├── crawler/
│   └── data/               # 本地 JSON 评论数据
└── tests/
    └── test_all.py
```

## 快速使用

```python
from nlp import recommend, analyze_single, get_statistics

comments = [
    {"content": "故宫建筑很壮观，讲解也很详细，适合亲子游", "rating": 5},
    {"content": "人太多，排队很久，体验一般", "rating": 2},
]

result = recommend(comments, "适合亲子的历史文化景点", top_n=3)
single = analyze_single("讲解详细，适合带孩子了解历史")
stats = get_statistics(comments)
```

也可以直接从本地 JSON 仓库读取：

```python
from nlp import JsonCommentRepository, recommend_from_repository

repo = JsonCommentRepository()
result = recommend_from_repository(
    query="适合亲子的历史文化景点",
    repository=repo,
    spot_id="spot_2",
    top_n=5,
)
```

## 数据访问接口

新增的 `repository.py` 是给后续数据库接入预留的数据口。推荐算法只依赖统一的 `list_comments()`，不关心底层是 JSON、MySQL 还是其他数据库。

### 当前 JSON 仓库

```python
from nlp.repository import JsonCommentRepository

repo = JsonCommentRepository()
comments = repo.list_comments(spot_id="spot_2", limit=100)
```

默认会读取存在且非空的本地文件：

```text
nlp/crawler/data/comments.json
nlp/crawler/data/ctrip_poi_75595_comments.json
nlp/crawler/data/mock_comments_100.json
```

支持的评论字段会被自动标准化：

```python
{
    "id": "评论ID",
    "spot_id": "景点ID",
    "content": "评论正文",
    "rating": 4.5,
    "user_name": "用户",
    "date": "时间"
}
```

原始字段不会丢失，只是在上述字段上做统一补齐。

### 后续数据库仓库

数据库接入时实现一个 loader 即可：

```python
from nlp.repository import DatabaseCommentRepository
from nlp import recommend_from_repository

def load_comments_from_db(spot_id=None, limit=None):
    # 示例：这里替换成 SQLAlchemy / ORM 查询
    rows = query_comment_rows(spot_id=spot_id, limit=limit)
    return [
        {
            "id": row.id,
            "spot_id": row.spot_id,
            "content": row.content,
            "rating": row.rating,
            "user_name": row.user_name,
            "date": row.created_at,
        }
        for row in rows
    ]

repo = DatabaseCommentRepository(load_comments_from_db)
result = recommend_from_repository("人少景美", repository=repo, top_n=10)
```

## 后端 API 端口

已在后端补充 NLP 路由，启动 FastAPI 后可通过以下接口调用：

```text
POST /api/v1/nlp/recommend
POST /api/v1/nlp/analyze
POST /api/v1/nlp/statistics
```

推荐接口请求体示例：

```json
{
  "query": "适合亲子的历史文化景点",
  "spot_id": "spot_2",
  "top_n": 5,
  "limit": 100,
  "min_rating": 3.0
}
```

如果请求体中传入 `comments`，接口会直接使用这批评论；如果不传，则默认从本地 JSON 仓库读取。后续切换数据库时，建议只改 `backend/services/nlp_engine.py` 中的数据加载逻辑，不需要改 NLP 算法层。

## 核心接口

### recommend()

```python
recommend(
    comments,
    query,
    top_n=10,
    min_rating=None,
    sentiment_filter=None,
    intent_filter=None,
)
```

返回结构包含：

```python
{
    "success": True,
    "query": "...",
    "query_analysis": {...},
    "total_comments": 100,
    "filtered_count": 80,
    "matched_count": 5,
    "results": [...],
    "statistics": {...},
    "elapsed_ms": 12.5
}
```

每条推荐结果包含 `match_detail`：

```python
{
    "intent_score": 0.8,
    "keyword_score": 0.7,
    "sentiment_score": 1.0,
    "rating_score": 0.9,
    "matched_keywords": ["亲子", "历史"]
}
```

### analyze_single()

分析单条评论的情感、意图和关键词。

```python
analyze_single("讲解详细，适合亲子游", rating=5)
```

### get_statistics()

统计评论总数、平均评分、评分分布、情感分布、意图分布和高频关键词。

```python
get_statistics(comments)
```

## 算法逻辑

### 意图识别

意图词库位于 `nlp/data/intent_lexicon.json`。当前支持：

| ID | 含义 |
| --- | --- |
| culture | 历史文化 |
| crowd | 人流拥挤程度 |
| scenery | 风景景观 |
| activity | 游玩活动 |
| season | 季节 |
| audience | 适合人群 |
| climate | 天气气候 |

意图识别现在将负权重词也视为“意图相关”。例如“排队久”“人太多”虽然是负面表达，但仍然属于 `crowd` 人流意图；好坏由情感模块判断。

### 情感分析

情感分析结合：

1. 原始评分：有 `rating` 时优先参考。
2. 情感词库：没有评分时根据正负词自动估分。
3. 否定词：支持“不、没、无、不是、并不、不要”等简单否定反转。
4. 程度副词：支持“非常、特别、很”等加权。

输出为：

```python
{
    "sentiment": "positive | neutral | negative",
    "sentiment_score": -1.0,
    "rating": 2.0,
    "confidence": "high | medium | low"
}
```

### 匹配排序

综合匹配分由四部分组成：

```text
total_score = 0.35 * 意图匹配
            + 0.30 * 关键词匹配
            + 0.20 * 情感匹配
            + 0.15 * 评分质量
```

优化点：

- 意图匹配使用加权重叠，而不是只判断主意图是否相等。
- 关键词匹配支持原文包含和分词交集，降低完全字符串匹配的漏召回。
- 情感分析结果和评分质量都会参与排序。
- 排序分相同的时候，会优先评分更高、内容更完整的评论。

## 依赖说明

推荐安装：

```bash
pip install jieba
```

如果环境没有 `jieba`，模块会自动使用内置的简易分词和关键词提取降级方案，保证接口可运行。安装 `jieba` 后，关键词质量会更好。

## 词库学习

默认不会在初始化时自动学习并改写词库，避免服务启动时产生隐式文件变更。

如需启用自动学习：

```bash
set NLP_AUTO_LEARN=1
```

也可以手动调用：

```python
from nlp.utils import learn_lexicon_from_comments
from nlp.intent_extractor import learn_intent_lexicon

learn_lexicon_from_comments(comments, min_freq=2)
learn_intent_lexicon(comments, min_freq=2)
```

## 测试

```bash
python -m nlp.tests.test_all
python -m nlp.tests.test_all --verbose
python -m nlp.tests.test_all --module recommender
```

如果系统没有 `python` 命令，可以使用实际 Python 解释器路径运行上述命令。
