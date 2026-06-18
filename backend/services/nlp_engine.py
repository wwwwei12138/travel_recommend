"""Thin backend service wrapper around the nlp package."""

import sys
from pathlib import Path
from typing import Dict, List, Optional


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from nlp import analyze_single, get_statistics, recommend  # noqa: E402
from nlp.repository import JsonCommentRepository  # noqa: E402


def _json_repository(json_path: Optional[str] = None) -> JsonCommentRepository:
    if json_path:
        resolved = Path(json_path).resolve()
        if PROJECT_ROOT not in resolved.parents and resolved != PROJECT_ROOT:
            raise ValueError("json_path must be inside the project directory")
        paths = [str(resolved)]
    else:
        paths = None
    return JsonCommentRepository(paths=paths)


def recommend_by_query(
    query: str,
    comments: Optional[List[Dict]] = None,
    spot_id: Optional[str] = None,
    limit: Optional[int] = None,
    top_n: int = 10,
    min_rating: Optional[float] = None,
    sentiment_filter: Optional[str] = None,
    intent_filter: Optional[str] = None,
    json_path: Optional[str] = None,
) -> Dict:
    provided_comments = comments is not None
    if comments is None:
        comments = _json_repository(json_path).list_comments(spot_id=spot_id, limit=limit)

    result = recommend(
        comments,
        query,
        top_n=top_n,
        min_rating=min_rating,
        sentiment_filter=sentiment_filter,
        intent_filter=intent_filter,
    )
    result["storage"] = "inline" if provided_comments else "json"
    result["spot_id"] = spot_id
    return result


def analyze_text(content: str, rating: Optional[float] = None) -> Dict:
    return analyze_single(content, rating=rating)


def statistics(
    comments: Optional[List[Dict]] = None,
    spot_id: Optional[str] = None,
    limit: Optional[int] = None,
    json_path: Optional[str] = None,
) -> Dict:
    if comments is None:
        comments = _json_repository(json_path).list_comments(spot_id=spot_id, limit=limit)
    return get_statistics(comments)
