"""生成模拟评论数据，用于开发和测试。

此模块不依赖外部网络请求，生成与下游 NLP 组件兼容的评论字典列表。
"""
from __future__ import annotations

import csv
import json
import random
import uuid
from datetime import datetime, timedelta
from typing import List, Dict, Optional


SAMPLE_USERS: List[str] = [
    "张三",
    "李四",
    "王五",
    "小红",
    "游客A",
    "游客B",
]

SAMPLE_PHRASES: List[str] = [
    "风景很美，值得一来",
    "人有点多，体验一般",
    "服务很好，工作人员很热情",
    "性价比高，适合家庭出游",
    "交通不太方便，建议自驾",
    "景点维护需要加强，部分地方脏乱",
    "适合拍照，景色很上镜",
    "门票偏贵，但体验还行",
    "适合周末短途游，玩一天足够",
    "推荐给朋友，下次还会来",
]


def _random_text(min_sentences: int = 1, max_sentences: int = 3) -> str:
    """生成随机评论文本。

    Args:
        min_sentences: 最少句子数。
        max_sentences: 最多句子数。

    Returns:
        拼接后的评论文本。
    """
    count = random.randint(min_sentences, max_sentences)
    return "。".join(random.choices(SAMPLE_PHRASES, k=count)) + "。"


def generate_mock_comments(spot_id: Optional[str] = None, n: int = 20) -> List[Dict]:
    """生成指定数量的模拟评论。

    每条评论是一个字典，包含：id、spot_id、user、text、rating（1-5）、date（ISO 格式字符串）。

    Args:
        spot_id: 景点 ID，若为 None 则随机生成。
        n: 要生成的评论数量。

    Returns:
        评论字典列表。
    """
    comments: List[Dict] = []
    today = datetime.utcnow()
    for _ in range(n):
        cid = str(uuid.uuid4())
        sid = spot_id if spot_id is not None else f"spot_{random.randint(1, 200)}"
        user = random.choice(SAMPLE_USERS)
        text = _random_text()
        rating = random.randint(1, 5)
        days_ago = random.randint(0, 365)
        date = (today - timedelta(days=days_ago)).isoformat() + "Z"
        comments.append({
            "id": cid,
            "spot_id": sid,
            "user": user,
            "text": text,
            "rating": rating,
            "date": date,
        })
    return comments


class MockCommentsGenerator:
    """辅助类：生成模拟评论，并可选地持久化到文件。"""

    def __init__(self, out_dir: Optional[str] = None):
        self.out_dir = out_dir

    def generate(self, spot_id: Optional[str] = None, n: int = 20) -> List[Dict]:
        """生成模拟评论。"""
        return generate_mock_comments(spot_id=spot_id, n=n)

    def save(self, comments: List[Dict], filepath: str) -> None:
        """将评论保存为 JSON 文件。"""
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(comments, f, ensure_ascii=False, indent=2)


def save_comments_csv(comments: List[Dict], filepath: str) -> None:
    """将评论字典列表保存为 CSV 文件，包含标准列。

    Args:
        comments: 评论字典列表。
        filepath: 输出文件路径。
    """
    keys = ["id", "spot_id", "user", "text", "rating", "date"]
    with open(filepath, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=keys)
        writer.writeheader()
        for c in comments:
            row = {k: c.get(k, "") for k in keys}
            writer.writerow(row)


if __name__ == "__main__":
    # 快速演示入口
    import argparse

    parser = argparse.ArgumentParser(description="为景点生成模拟评论")
    parser.add_argument("--spot-id", dest="spot_id", help="景点 ID", default=None)
    parser.add_argument("--n", dest="n", type=int, default=20, help="生成的评论数量")
    parser.add_argument("--out", dest="out", help="输出 JSON 文件路径", default=None)
    args = parser.parse_args()

    comments = generate_mock_comments(spot_id=args.spot_id, n=args.n)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(comments, f, ensure_ascii=False, indent=2)
        print(f"已保存 {len(comments)} 条评论到 {args.out}")
    else:
        print(f"生成了 {len(comments)} 条模拟评论（未写入文件）")

