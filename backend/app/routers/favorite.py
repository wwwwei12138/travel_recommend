from pydantic import BaseModel
from fastapi import APIRouter, Header
from app.database import db
from app.utils.response import success, error
from app.routers.user import get_user_from_token

router = APIRouter(prefix="/api/v1", tags=["收藏"])

class AddFavoriteRequest(BaseModel):
    spotId: int

def _get_user_id(auth):
    payload = get_user_from_token(auth.replace("Bearer ", "")) if auth else None
    return payload.get("user_id") if payload else None

@router.get("/favorites")
async def get_favorites(Authorization: str = Header(None)):
    user_id = _get_user_id(Authorization)
    if not user_id:
        return error(message="请先登录", code=401)
    try:
        cursor = db.mysql.cursor()
        cursor.execute("""
            SELECT s.id, s.name, s.image_url, s.rating, s.intro, s.description, s.tags, f.created_at as collectedAt
            FROM favorites f JOIN spots s ON f.spot_id = s.id
            WHERE f.user_id = %s AND f.status = 1 AND s.status = 1
            ORDER BY f.created_at DESC
        """, (user_id,))
        items = cursor.fetchall()
        cursor.close()
        result = []
        for item in items:
            spot = {
                "id": item["id"], "name": item["name"],
                "imageUrl": item.get("image_url") or "", "image_url": item.get("image_url") or "",
                "rating": item.get("rating") or 0,
                "intro": item.get("intro") or (item.get("description") or "")[:50],
                "description": item.get("description") or "",
            }
            if item.get("tags"):
                spot["tags"] = item["tags"].split(",")
            else:
                spot["tags"] = []
            ca = item["collectedAt"]
            spot["collectedAt"] = ca.strftime("%Y-%m-%d %H:%M:%S") if hasattr(ca, "strftime") else str(ca or "")
            result.append(spot)
        return success(data=result)
    except Exception as e:
        return error(message=f"获取收藏列表失败: {str(e)}", code=500)

@router.post("/favorites")
async def add_favorite(body: AddFavoriteRequest, Authorization: str = Header(None)):
    user_id = _get_user_id(Authorization)
    if not user_id:
        return error(message="请先登录", code=401)
    try:
        cursor = db.mysql.cursor()
        cursor.execute("SELECT id FROM spots WHERE id = %s AND status = 1", (body.spotId,))
        if not cursor.fetchone():
            cursor.close()
            return error(message="景点不存在", code=404)
        cursor.execute("""
            INSERT INTO favorites (user_id, spot_id, status, created_at) VALUES (%s, %s, 1, NOW())
            ON DUPLICATE KEY UPDATE status = 1, created_at = NOW()
        """, (user_id, body.spotId))
        db.mysql.commit()
        cursor.close()
        return success(message="收藏成功")
    except Exception as e:
        return error(message=f"收藏失败: {str(e)}", code=500)

@router.delete("/favorites/{spotId}")
async def remove_favorite(spotId: int, Authorization: str = Header(None)):
    user_id = _get_user_id(Authorization)
    if not user_id:
        return error(message="请先登录", code=401)
    try:
        cursor = db.mysql.cursor()
        cursor.execute("UPDATE favorites SET status = 0 WHERE user_id = %s AND spot_id = %s", (user_id, spotId))
        db.mysql.commit()
        cursor.close()
        return success(message="取消收藏成功")
    except Exception as e:
        return error(message=f"取消收藏失败: {str(e)}", code=500)
