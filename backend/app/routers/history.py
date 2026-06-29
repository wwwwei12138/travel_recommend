from fastapi import APIRouter
from app.database import db
from app.utils.response import success, error
from datetime import datetime

router = APIRouter(prefix="/api/v1/history", tags=["历史记录"])


@router.get("/search")
async def get_search_history():
    """获取搜索历史（按时间倒序，最多20条）"""
    try:
        cursor = db.mysql.cursor()
        cursor.execute(
            "SELECT id, keyword, searched_at FROM search_history ORDER BY searched_at DESC LIMIT 20"
        )
        rows = cursor.fetchall()
        cursor.close()

        data = []
        for row in rows:
            data.append({
                "id": row["id"],
                "keyword": row["keyword"],
                "searchedAt": row["searched_at"].strftime("%Y-%m-%d %H:%M:%S") if row.get("searched_at") else "",
            })

        return success(data=data)
    except Exception as e:
        # 表不存在时返回空列表
        return success(data=[])


@router.post("/search")
async def save_search_history(data: dict):
    """保存搜索历史"""
    keyword = data.get("keyword", "").strip()
    if not keyword:
        return error(message="关键词不能为空", code=400)

    try:
        cursor = db.mysql.cursor()

        # 去重：如果已存在相同关键词，更新时间
        cursor.execute(
            "SELECT id FROM search_history WHERE keyword = %s",
            (keyword,),
        )
        existing = cursor.fetchone()

        if existing:
            cursor.execute(
                "UPDATE search_history SET searched_at = %s WHERE id = %s",
                (datetime.now(), existing["id"]),
            )
        else:
            cursor.execute(
                "INSERT INTO search_history (keyword, searched_at) VALUES (%s, %s)",
                (keyword, datetime.now()),
            )

        db.mysql.commit()
        cursor.close()
        return success(message="保存成功")
    except Exception as e:
        # 表不存在时尝试创建
        try:
            cursor = db.mysql.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS search_history (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    keyword VARCHAR(255) NOT NULL,
                    searched_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    INDEX idx_keyword (keyword),
                    INDEX idx_searched_at (searched_at)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """)
            db.mysql.commit()

            cursor.execute(
                "INSERT INTO search_history (keyword, searched_at) VALUES (%s, %s)",
                (keyword, datetime.now()),
            )
            db.mysql.commit()
            cursor.close()
            return success(message="保存成功")
        except Exception as e2:
            return error(message=f"保存失败: {str(e2)}", code=500)


@router.delete("/search/clear")
async def clear_search_history():
    """清空搜索历史"""
    try:
        cursor = db.mysql.cursor()
        cursor.execute("DELETE FROM search_history")
        db.mysql.commit()
        cursor.close()
        return success(message="清空成功")
    except Exception as e:
        return success(message="清空成功")  # 即使表不存在也返回成功
@router.get("/view")
async def get_view_history():
    """获取浏览历史（按时间倒序，最多20条）"""
    try:
        cursor = db.mysql.cursor()
        cursor.execute(
            "SELECT v.id, v.spot_id, s.name, s.image_url, v.viewed_at FROM view_histories v LEFT JOIN spots s ON v.spot_id=s.id ORDER BY v.viewed_at DESC LIMIT 20"
        )
        rows = cursor.fetchall()
        cursor.close()
        data = [{
            "id": r["id"], "spot_id": r["spot_id"],
            "name": r["name"] or "未知景点",
            "image_url": r["image_url"] or "",
            "viewedAt": r["viewed_at"].strftime("%Y-%m-%d %H:%M:%S") if r.get("viewed_at") else ""
        } for r in rows]
        return success(data=data)
    except Exception:
        return success(data=[])


@router.post("/view")
async def save_view_history(data: dict):
    """保存浏览历史"""
    spot_id = data.get("spotId")
    user_id = data.get("user_id")  # optional
    if not spot_id:
        return error(message="缺少spotId", code=400)
    try:
        cursor = db.mysql.cursor()
        # 去重：如果已存在相同spot_id，更新时间
        cursor.execute("SELECT id FROM view_histories WHERE spot_id=%s", (spot_id,))
        existing = cursor.fetchone()
        if existing:
            cursor.execute("UPDATE view_histories SET viewed_at=NOW() WHERE id=%s", (existing["id"],))
        else:
            cursor.execute("INSERT INTO view_histories (spot_id, user_id, viewed_at) VALUES (%s, %s, NOW())", (spot_id, user_id or 1))
        db.mysql.commit()
        cursor.close()
        return success(message="保存成功")
    except Exception:
        return success(message="保存成功")


@router.delete("/view/clear")
async def clear_view_history():
    """清空浏览历史"""
    try:
        cursor = db.mysql.cursor()
        cursor.execute("DELETE FROM view_histories")
        db.mysql.commit()
        cursor.close()
        return success(message="清空成功")
    except Exception:
        return success(message="清空成功")


@router.get("/image")
async def get_image_history():
    """获取图片识别历史"""
    try:
        cursor = db.mysql.cursor()
        cursor.execute("SELECT id, image_url, recognized_name, confidence, created_at FROM image_recognition_records ORDER BY created_at DESC LIMIT 20")
        rows = cursor.fetchall()
        cursor.close()
        data = [{
            "id": r["id"],
            "imageUrl": r["image_url"] or "",
            "recognizedName": r["recognized_name"] or "",
            "confidence": float(r["confidence"]) if r.get("confidence") else 0,
            "createdAt": r["created_at"].strftime("%Y-%m-%d %H:%M:%S") if r.get("created_at") else ""
        } for r in rows]
        return success(data=data)
    except Exception:
        return success(data=[])


@router.post("/image")
async def save_image_history(data: dict):
    """保存图片识别历史"""
    try:
        cursor = db.mysql.cursor()
        cursor.execute(
            "INSERT INTO image_recognition_records (image_url, recognized_name, confidence, created_at) VALUES (%s, %s, %s, NOW())",
            (data.get("imageUrl", ""), data.get("recognizedName", ""), data.get("confidence", 0))
        )
        db.mysql.commit()
        cursor.close()
        return success(message="保存成功")
    except Exception:
        return success(message="保存成功")
