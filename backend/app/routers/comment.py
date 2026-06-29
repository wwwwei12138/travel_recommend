import json
from pydantic import BaseModel
from fastapi import APIRouter, Header, Query
from app.database import db
from app.utils.response import success, error
from app.routers.user import get_current_user_id

router = APIRouter(prefix="/api/v1", tags=["评论"])

class AddCommentRequest(BaseModel):
    spotId: int
    content: str
    rating: float = 5.0
    images: str = None

class ReplyCommentRequest(BaseModel):
    content: str

@router.get("/spot/{spotId}/comments")
async def get_comments(spotId: int, page: int = Query(1), size: int = Query(20)):
    try:
        cursor = db.mysql.cursor()
        offset = (page - 1) * size
        cursor.execute("""
            SELECT c.id, c.user_id, c.rating, c.content, c.images, c.likes, c.reply, c.created_at,
                   u.nickname, u.avatar_url
            FROM comments c LEFT JOIN users u ON c.user_id = u.id
            WHERE c.spot_id = %s AND c.status = 1
            ORDER BY c.created_at DESC LIMIT %s OFFSET %s
        """, (spotId, size, offset))
        items = cursor.fetchall()
        cursor.execute("SELECT COUNT(*) as total FROM comments WHERE spot_id = %s AND status = 1", (spotId,))
        total = cursor.fetchone()["total"]
        cursor.close()
        result = []
        for item in items:
            images = []
            if item.get("images"):
                try: images = json.loads(item["images"])
                except: pass
            ca = item["created_at"]
            ds = ca.strftime("%Y-%m-%d") if hasattr(ca, "strftime") else str(ca or "")[:10]
            result.append({
                "id": item["id"],
                "user": item.get("nickname") or f"用户{item['user_id']}",
                "avatar": item.get("avatar_url") or "",
                "rating": item.get("rating") or 5,
                "content": item["content"],
                "images": images,
                "likes": item.get("likes") or 0,
                "reply": item.get("reply"),
                "date": ds,
            })
        return success(data={"total": total, "page": page, "page_size": size, "items": result})
    except Exception as e:
        return error(message=f"获取评论失败: {str(e)}", code=500)

@router.post("/comments")
async def add_comment(body: AddCommentRequest, Authorization: str = Header(None)):
    user_id = get_current_user_id(Authorization)
    if not user_id:
        return error(message="请先登录", code=401)
    try:
        cursor = db.mysql.cursor()
        cursor.execute(
            "INSERT INTO comments (user_id, spot_id, rating, content, images, created_at) VALUES (%s, %s, %s, %s, %s, NOW())",
            (user_id, body.spotId, body.rating, body.content, body.images)
        )
        db.mysql.commit()
        cursor.close()
        return success(message="评论成功")
    except Exception as e:
        return error(message=f"评论失败: {str(e)}", code=500)

@router.post("/comments/{commentId}/like")
async def like_comment(commentId: int, Authorization: str = Header(None)):
    user_id = get_current_user_id(Authorization)
    if not user_id:
        return error(message="请先登录", code=401)
    try:
        cursor = db.mysql.cursor()
        cursor.execute("UPDATE comments SET likes = likes + 1 WHERE id = %s AND status = 1", (commentId,))
        db.mysql.commit()
        cursor.close()
        return success(message="点赞成功")
    except Exception as e:
        return error(message=f"点赞失败: {str(e)}", code=500)

@router.post("/comments/{commentId}/reply")
async def reply_comment(commentId: int, body: ReplyCommentRequest, Authorization: str = Header(None)):
    user_id = get_current_user_id(Authorization)
    if not user_id:
        return error(message="请先登录", code=401)
    try:
        cursor = db.mysql.cursor()
        cursor.execute("UPDATE comments SET reply = %s WHERE id = %s AND status = 1", (body.content, commentId))
        db.mysql.commit()
        cursor.close()
        return success(message="回复成功")
    except Exception as e:
        return error(message=f"回复失败: {str(e)}", code=500)
