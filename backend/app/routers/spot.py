from fastapi import APIRouter, Header
from app.database import db
from app.routers.user import get_current_user_id
from app.utils.response import success, error
import json

router = APIRouter(prefix="/api/v1", tags=["景点"])


import os
import glob


# 图片目录
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SPOT_IMAGES_DIR = os.path.join(BASE_DIR, "static", "images", "spots")
BASE_IMAGE_URL = "http://localhost:8000/static/images/spots"


def _get_spot_image(name: str) -> str:
    """
    根据景点名称从 spots 目录中查找对应图片
    文件名格式为：{id}_{景点名}.{扩展名}
    例如：1_故宫.jpeg, 5_长城.png
    如果找不到对应图片，返回 picsum 兜底
    """
    # 如果目录不存在，直接返回兜底
    if not os.path.exists(SPOT_IMAGES_DIR):
        return f"https://picsum.photos/seed/{name}/400/300"
    
    # 遍历 spots 目录下所有图片文件
    for ext in ['*.jpg', '*.jpeg', '*.png', '*.webp']:
        pattern = os.path.join(SPOT_IMAGES_DIR, ext)
        for filepath in glob.glob(pattern):
            filename = os.path.basename(filepath)
            # 从文件名中提取景点名（去掉前面的 id_ 和扩展名）
            # 例如: "1_故宫.jpeg" -> "故宫"
            parts = filename.rsplit('.', 1)[0].split('_', 1)
            if len(parts) == 2:
                spot_name_in_file = parts[1]
                # 如果景点名称匹配（包含关系或完全匹配）
                if name == spot_name_in_file or name.startswith(spot_name_in_file) or spot_name_in_file.startswith(name):
                    return f"{BASE_IMAGE_URL}/{filename}"
    
    return f"https://picsum.photos/seed/{name}/400/300"


def _format_spot(spot: dict) -> dict:
    """
    将数据库景点记录转换为前端期望的格式
    """
    # tags 字符串转数组
    tags = []
    if spot.get('tags'):
        tags = [t.strip() for t in spot['tags'].split(',') if t.strip()]

    name = spot['name']
    image_url = _get_spot_image(name)

    # 按不同 endpoint 组装不同粒度的数据
    return {
        "id": spot['id'],
        "name": name,
        "intro": spot.get('description', '') or '暂无描述',
        "description": spot.get('description', '') or '暂无描述',
        "imageUrl": image_url,
        "city": spot.get('city', ''),
        "tags": tags,
        "rating": 4.5,
        "reviews": 12580,
        "address": spot.get('address', '') or '请查看景区官网',
        "openingHours": spot.get('opening_hours', '') or '请以景区公告为准',
        "price": 0,
        "heat_score": spot.get('heat_score', 0),
        "buy_url": spot.get('buy_url', '') or f"https://example.com/ticket/{spot['id']}",
    }


@router.get("/spots")
async def get_all_spots():
    """获取所有景点列表"""
    try:
        cursor = db.mysql.cursor()
        cursor.execute(
            "SELECT id, name, city, description, image_url, tags, buy_url, heat_score, address, opening_hours FROM spots WHERE status=1 ORDER BY heat_score DESC LIMIT 20"
        )
        spots = cursor.fetchall()
        cursor.close()

        data = [_format_spot(s) for s in spots]
        return success(data=data)
    except Exception as e:
        return error(message=str(e), code=500)


def _get_spot_comments(spot_id: int) -> list:
    """从数据库获取景点评论"""
    try:
        cursor = db.mysql.cursor()
        cursor.execute(
            "SELECT c.id, c.user_id, c.rating, c.content, c.likes, c.reply, c.images, c.created_at, u.nickname, u.avatar_url FROM comments c LEFT JOIN users u ON c.user_id = u.id WHERE c.spot_id = %s AND c.status = 1 ORDER BY c.created_at DESC LIMIT 50",
            (spot_id,)
        )
        rows = cursor.fetchall()
        cursor.close()
        comments = []
        for row in rows:
            images = []
            if row.get('images'):
                try:
                    images = json.loads(row['images'])
                except Exception:
                    images = []
            comments.append({
                "id": row['id'],
                "user": row['nickname'] or f"用户{row['user_id']}",
                "avatar": row['avatar_url'] or f"https://picsum.photos/id/{row['id'] % 100}/40/40",
                "rating": float(row['rating']),
                "content": row['content'],
                "date": row['created_at'].strftime("%Y-%m-%d") if row['created_at'] else "",
                "likes": row['likes'] or 0,
                "reply": row['reply'],
                "images": images,
            })
        return comments
    except Exception:
        return []


def _get_spot_routes(spot_id: int) -> list:
    """从数据库获取推荐路线"""
    try:
        cursor = db.mysql.cursor()
        cursor.execute(
            "SELECT title, description, duration, icon, image_url FROM spot_routes WHERE spot_id=%s ORDER BY id",
            (spot_id,)
        )
        rows = cursor.fetchall()
        cursor.close()
        return [{
            "icon": row['icon'] or "🚶",
            "title": row['title'],
            "desc": row['description'] or "",
            "duration": row['duration'] or "",
        } for row in rows]
    except Exception:
        return []


def _get_spot_foods(spot_id: int) -> list:
    """从数据库获取周边美食"""
    try:
        cursor = db.mysql.cursor()
        cursor.execute(
            "SELECT name, price, description, image_url FROM spot_foods WHERE spot_id=%s ORDER BY id",
            (spot_id,)
        )
        rows = cursor.fetchall()
        cursor.close()
        return [{
            "name": row['name'],
            "price": row['price'] or "",
            "desc": row['description'] or "",
        } for row in rows]
    except Exception:
        return []


@router.get("/spot/{spot_id}")
async def get_spot_detail(spot_id: int):
    """根据景点ID获取详细信息"""
    try:
        # 先从Redis缓存读取（Redis不可用时跳过缓存）
        cache_key = f"spot:{spot_id}"
        try:
            cached = db.redis.get(cache_key)
            if cached:
                return success(data=json.loads(cached))
        except Exception:
            pass  # Redis不可用，跳过缓存

        # 缓存未命中，查MySQL
        cursor = db.mysql.cursor()
        cursor.execute(
            "SELECT id, name, city, description, image_url, tags, buy_url, heat_score, address, opening_hours FROM spots WHERE id = %s",
            (spot_id,)
        )
        spot = cursor.fetchone()
        cursor.close()

        if not spot:
            return error(message="景点不存在", code=404)

        # 组装详情
        base = _format_spot(spot)

        # 从数据库获取评论、路线、美食
        comments = _get_spot_comments(spot_id)
        routes = _get_spot_routes(spot_id)
        foods = _get_spot_foods(spot_id)

        detail = {
            **base,
            "routes": routes if routes else [
                {"icon": "🚶", "title": "经典半日游", "desc": "建议上午游览，可参观主要景点", "duration": "约3-4小时"},
                {"icon": "🚗", "title": "全景一日游", "desc": "深度游览，全面体验景点魅力", "duration": "约6-8小时"},
            ],
            "foods": foods if foods else [
                {"name": f"{base['name']}特色小吃", "price": "¥30-60", "desc": "当地特色美食，值得一试"},
                {"name": f"{base['name']}主题餐厅", "price": "¥60-120", "desc": "环境优雅，适合家庭聚餐"},
            ],
            "comments": comments,
        }

        # 写入缓存（Redis不可用时忽略）
        try:
            db.redis.setex(cache_key, 300, json.dumps(detail, ensure_ascii=False))
        except Exception:
            pass  # Redis不可用，跳过缓存写入

        return success(data=detail)
    except Exception as e:
        return error(message=str(e), code=500)


@router.post("/spot/{spot_id}/comment")
async def add_comment(spot_id: int, data: dict, Authorization: str = Header(None)):
    """用户发表评论（支持登录用户和游客）"""
    try:
        user_id = get_current_user_id(Authorization)
        username = data.get('username', '游客')
        avatar = data.get('avatar', '')
        rating = data.get('rating', 5.0)
        content = data.get('content', '')
        images = data.get('images', [])

        if not content.strip():
            return error(message="评论内容不能为空", code=400)

        cursor = db.mysql.cursor()
        cursor.execute(
            "INSERT INTO comments (spot_id, user_id, username, avatar, rating, content, images, likes, status) VALUES (%s, %s, %s, %s, %s, %s, %s, 0, 0)",
            (spot_id, user_id, username, avatar, rating, content, json.dumps(images, ensure_ascii=False))
        )
        db.mysql.commit()
        comment_id = cursor.lastrowid
        cursor.close()

        # 清除该景点的缓存，下次请求会重新加载
        try:
            db.redis.delete(f"spot:{spot_id}")
        except Exception:
            pass

        return success(data={"id": comment_id, "message": "评论成功"})
    except Exception as e:
        return error(message=str(e), code=500)


@router.post("/comment/{comment_id}/like")
async def like_comment(comment_id: int):
    """点赞评论"""
    try:
        cursor = db.mysql.cursor()
        cursor.execute("UPDATE comments SET likes = likes + 1 WHERE id = %s", (comment_id,))
        db.mysql.commit()
        cursor.close()
        return success(message="点赞成功")
    except Exception as e:
        return error(message=str(e), code=500)


@router.post("/comment/{comment_id}/reply")
async def reply_comment(comment_id: int, data: dict):
    """回复评论（商家回复）"""
    try:
        reply_text = data.get('reply', '')
        if not reply_text.strip():
            return error(message="回复内容不能为空", code=400)
        cursor = db.mysql.cursor()
        cursor.execute("UPDATE comments SET reply = %s WHERE id = %s", (reply_text, comment_id))
        db.mysql.commit()
        cursor.close()
        return success(message="回复成功")
    except Exception as e:
        return error(message=str(e), code=500)


