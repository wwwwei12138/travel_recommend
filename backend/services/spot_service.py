import json
import logging
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


logger = logging.getLogger(__name__)

BACKEND_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = BACKEND_ROOT.parent

LOCAL_SPOT_PATHS = [
    BACKEND_ROOT / "data" / "spots.json",
    PROJECT_ROOT / "nlp" / "data" / "scenic_spots.json",
]


def _to_float(value: Any, default: float = 0.0) -> float:
    try:
        if value in (None, ""):
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def _to_int(value: Any, default: int = 0) -> int:
    try:
        if value in (None, ""):
            return default
        return int(float(value))
    except (TypeError, ValueError):
        return default


def _normalize_tags(value: Any) -> List[str]:
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if not value:
        return []
    if isinstance(value, str):
        raw = value.strip()
        if not raw:
            return []
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, list):
                return [str(item).strip() for item in parsed if str(item).strip()]
        except json.JSONDecodeError:
            pass
        return [item.strip() for item in re.split(r"[,，、/|]", raw) if item.strip()]
    return []


def normalize_spot(raw: Dict[str, Any]) -> Dict[str, Any]:
    description = raw.get("description") or raw.get("intro") or ""
    image_url = raw.get("image_url") or raw.get("imageUrl") or ""
    opening_hours = raw.get("opening_hours") or raw.get("openingHours") or ""
    buy_url = raw.get("buy_url") or raw.get("buyUrl") or ""

    return {
        "id": raw.get("id"),
        "name": str(raw.get("name") or "").strip(),
        "city": str(raw.get("city") or "").strip(),
        "image_url": str(image_url or "").strip(),
        "description": str(description or "").strip(),
        "intro": str(raw.get("intro") or description or "").strip(),
        "tags": _normalize_tags(raw.get("tags")),
        "rating": _to_float(raw.get("rating")),
        "reviews": _to_int(raw.get("reviews")),
        "price": _to_float(raw.get("price")),
        "address": str(raw.get("address") or "").strip(),
        "opening_hours": str(opening_hours or "").strip(),
        "buy_url": str(buy_url or "").strip(),
    }


def _load_spots_from_database(limit: Optional[int] = None) -> List[Dict[str, Any]]:
    try:
        try:
            from models.database import SessionLocal
            from models.spot import Spot
        except ImportError:
            from backend.models.database import SessionLocal
            from backend.models.spot import Spot

        db = SessionLocal()
        try:
            query = db.query(Spot).filter(Spot.status == 1)
            if limit:
                query = query.limit(limit)
            rows = query.all()
            return [normalize_spot(row.to_dict()) for row in rows if row.name]
        finally:
            db.close()
    except Exception as exc:  # pragma: no cover - depends on local DB state
        logger.warning("load spots from database failed: %s", exc)
        return []


def _load_spots_from_json(limit: Optional[int] = None) -> List[Dict[str, Any]]:
    spots: List[Dict[str, Any]] = []
    for path in LOCAL_SPOT_PATHS:
        if not path.exists() or path.stat().st_size == 0:
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            logger.warning("load spots from %s failed: %s", path, exc)
            continue

        if isinstance(data, dict):
            data = data.get("spots") or data.get("data") or []
        if not isinstance(data, list):
            continue

        for item in data:
            if not isinstance(item, dict):
                continue
            spot = normalize_spot(item)
            if spot["id"] is not None and spot["name"]:
                spots.append(spot)
                if limit and len(spots) >= limit:
                    return spots
    return spots


def load_spots(limit: Optional[int] = None) -> Tuple[List[Dict[str, Any]], str]:
    db_spots = _load_spots_from_database(limit=limit)
    if db_spots:
        return db_spots, "database"

    json_spots = _load_spots_from_json(limit=limit)
    if json_spots:
        return json_spots, "json"

    return [], "empty"


def list_spots(limit: Optional[int] = None) -> List[Dict[str, Any]]:
    spots, _ = load_spots(limit=limit)
    return spots


def get_spot(spot_id: int) -> Optional[Dict[str, Any]]:
    spots, _ = load_spots()
    for spot in spots:
        if str(spot.get("id")) == str(spot_id):
            return spot
    return None


def hot_spots(limit: int = 6) -> List[Dict[str, Any]]:
    spots, _ = load_spots()
    return sorted(spots, key=lambda item: item.get("rating", 0), reverse=True)[:limit]
