from pydantic import BaseModel
from fastapi import APIRouter, Header
from app.database import db
from app.utils.response import success, error
from app.routers.user import get_current_user_id

router = APIRouter(prefix="/api/v1/spot", tags=["UGC内容"])

class AddRouteRequest(BaseModel):
    title: str
    desc: str = ""
    duration: str = ""
    icon: str = "🚶"
    imageUrl: str = ""

class AddFoodRequest(BaseModel):
    name: str
    price: str = ""
    desc: str = ""
    imageUrl: str = ""

@router.post("/{spotId}/routes")
async def add_route(spotId: int, body: AddRouteRequest, Authorization: str = Header(None)):
    user_id = get_current_user_id(Authorization)
    if not user_id:
        return error(message="请先登录", code=401)
    try:
        cursor = db.mysql.cursor()
        cursor.execute(
            "INSERT INTO spot_routes (spot_id, user_id, title, description, duration, icon, image_url, created_at) VALUES (%s, %s, %s, %s, %s, %s, %s, NOW())",
            (spotId, user_id, body.title, body.desc, body.duration, body.icon, body.imageUrl)
        )
        db.mysql.commit()
        cursor.close()
        return success(message="路线添加成功")
    except Exception as e:
        return error(message=f"添加失败: {str(e)}", code=500)

@router.post("/{spotId}/foods")
async def add_food(spotId: int, body: AddFoodRequest, Authorization: str = Header(None)):
    user_id = get_current_user_id(Authorization)
    if not user_id:
        return error(message="请先登录", code=401)
    try:
        cursor = db.mysql.cursor()
        cursor.execute(
            "INSERT INTO spot_foods (spot_id, user_id, name, price, description, image_url, created_at) VALUES (%s, %s, %s, %s, %s, %s, NOW())",
            (spotId, user_id, body.name, body.price, body.desc, body.imageUrl)
        )
        db.mysql.commit()
        cursor.close()
        return success(message="美食添加成功")
    except Exception as e:
        return error(message=f"添加失败: {str(e)}", code=500)

@router.get("/{spotId}/ugc")
async def get_spot_ugc(spotId: int):
    try:
        cursor = db.mysql.cursor()
        cursor.execute("SELECT id, title, description, duration, icon, image_url FROM spot_routes WHERE spot_id = %s AND audit_status = 1 ORDER BY created_at DESC", (spotId,))
        routes_raw = cursor.fetchall()
        cursor.execute("SELECT id, name, price, description, image_url FROM spot_foods WHERE spot_id = %s AND audit_status = 1 ORDER BY created_at DESC", (spotId,))
        foods_raw = cursor.fetchall()
        cursor.close()
        routes = [{"icon": r.get("icon") or "🚶", "title": r["title"], "desc": r.get("description") or "", "duration": r.get("duration") or "", "imageUrl": r.get("image_url") or ""} for r in routes_raw]
        foods = [{"name": f["name"], "price": f.get("price") or "", "desc": f.get("description") or "", "imageUrl": f.get("image_url") or ""} for f in foods_raw]
        return success(data={"routes": routes, "foods": foods})
    except Exception as e:
        return error(message=f"获取失败: {str(e)}", code=500)
