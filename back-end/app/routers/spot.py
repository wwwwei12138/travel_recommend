from fastapi import APIRouter
from app.database import db
from app.utils.response import success, error
import json

router = APIRouter(prefix="/api/v1", tags=["景点"])


@router.get("/spots")
async def get_all_spots():
    """获取所有景点列表"""
    try:
        cursor = db.mysql.cursor()
        cursor.execute("SELECT id, name, city, description, image_url, tags, buy_url FROM spots LIMIT 100")
        spots = cursor.fetchall()
        cursor.close()
        
        # tags 字符串转数组
        for spot in spots:
            if spot.get('tags'):
                spot['tags'] = spot['tags'].split(',')
            else:
                spot['tags'] = []
        
        return success(data=spots)
    except Exception as e:
        return error(message=str(e), code=500)


@router.get("/spot/{spot_id}")
async def get_spot_detail(spot_id: int):
    """根据景点ID获取详细信息"""
    try:
        # 先从Redis缓存读取
        cache_key = f"spot:{spot_id}"
        cached = db.redis.get(cache_key)
        if cached:
            data = json.loads(cached)
            # 确保 tags 是数组
            if isinstance(data.get('tags'), str):
                data['tags'] = data['tags'].split(',')
            return success(data=data)
        
        # 缓存未命中，查MySQL
        cursor = db.mysql.cursor()
        cursor.execute(
            "SELECT id, name, city, description, image_url, tags, buy_url FROM spots WHERE id = %s",
            (spot_id,)
        )
        spot = cursor.fetchone()
        cursor.close()
        
        if not spot:
            return error(message="景点不存在", code=404)
        
        # tags 字符串转数组
        if spot.get('tags'):
            spot['tags'] = spot['tags'].split(',')
        else:
            spot['tags'] = []
        
        # 写入缓存（5分钟）
        db.redis.setex(cache_key, 300, json.dumps(spot, ensure_ascii=False))
        
        return success(data=spot)
    except Exception as e:
        return error(message=str(e), code=500)