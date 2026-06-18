"""
Data access boundary for the NLP module.

The recommender works with normalized comment dictionaries. Today those
comments can come from local JSON files; later a backend service can pass a
database loader without changing the NLP algorithms.
"""

import json
import os
from typing import Callable, Dict, Iterable, List, Optional, Protocol, Sequence

from .utils import get_content, get_rating, get_crawler_data_dir


Comment = Dict


class CommentRepository(Protocol):
    """Minimal port that JSON storage and database storage both implement."""

    def list_comments(
        self,
        spot_id: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> List[Comment]:
        ...


def get_default_json_paths() -> List[str]:
    data_dir = get_crawler_data_dir()
    candidates = [
        os.path.join(data_dir, "comments.json"),
        os.path.join(data_dir, "ctrip_poi_75595_comments.json"),
        os.path.join(data_dir, "mock_comments_100.json"),
    ]
    return [path for path in candidates if os.path.exists(path) and os.path.getsize(path) > 0]


def normalize_comment(comment: Dict) -> Comment:
    """Return a stable comment shape while preserving original fields."""
    normalized = dict(comment)

    content = get_content(comment)
    rating = get_rating(comment)
    comment_id = (
        comment.get("id")
        or comment.get("comment_id")
        or comment.get("review_id")
        or ""
    )
    spot_id = (
        comment.get("spot_id")
        or comment.get("poi_id")
        or comment.get("scenic_id")
        or ""
    )

    normalized["id"] = str(comment_id) if comment_id is not None else ""
    normalized["spot_id"] = str(spot_id) if spot_id is not None else ""
    normalized["content"] = content
    normalized["rating"] = rating
    normalized["user_name"] = str(
        comment.get("user_name")
        or comment.get("user")
        or comment.get("username")
        or ""
    )
    normalized["date"] = str(comment.get("date") or comment.get("created_at") or "")
    return normalized


def _row_to_dict(row) -> Dict:
    if isinstance(row, dict):
        return row
    if hasattr(row, "_mapping"):
        return dict(row._mapping)
    if hasattr(row, "__dict__"):
        return {k: v for k, v in vars(row).items() if not k.startswith("_")}
    return dict(row)


class JsonCommentRepository:
    """Read comments from one or more local JSON files."""

    name = "json"

    def __init__(self, paths: Optional[Sequence[str]] = None):
        self.paths = list(paths) if paths else get_default_json_paths()

    def list_comments(
        self,
        spot_id: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> List[Comment]:
        comments: List[Comment] = []
        wanted_spot = str(spot_id) if spot_id not in (None, "") else None

        for path in self.paths:
            if not os.path.exists(path) or os.path.getsize(path) == 0:
                continue
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                data = data.get("comments", [])
            if not isinstance(data, list):
                continue

            for raw in data:
                if not isinstance(raw, dict):
                    continue
                comment = normalize_comment(raw)
                if wanted_spot and comment.get("spot_id") != wanted_spot:
                    continue
                comments.append(comment)
                if limit and len(comments) >= limit:
                    return comments

        return comments


class DatabaseCommentRepository:
    """
    Adapter for future database access.

    loader receives spot_id and limit keyword arguments and returns rows as
    dictionaries or dict-like objects. SQLAlchemy service code can wrap model
    rows before handing them to this repository.
    """

    name = "database"

    def __init__(self, loader: Callable[..., Iterable[Dict]]):
        self.loader = loader

    def list_comments(
        self,
        spot_id: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> List[Comment]:
        rows = self.loader(spot_id=spot_id, limit=limit)
        comments = [normalize_comment(_row_to_dict(row)) for row in rows]
        if limit:
            return comments[:limit]
        return comments


def get_comment_repository(
    storage: str = "json",
    json_paths: Optional[Sequence[str]] = None,
    db_loader: Optional[Callable[..., Iterable[Dict]]] = None,
) -> CommentRepository:
    if storage == "json":
        return JsonCommentRepository(json_paths)
    if storage == "database":
        if db_loader is None:
            raise ValueError("db_loader is required when storage='database'")
        return DatabaseCommentRepository(db_loader)
    raise ValueError(f"unsupported comment storage: {storage}")
