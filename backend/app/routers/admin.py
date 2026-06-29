import hashlib, jwt, datetime, json
import base64, httpx
from fastapi import APIRouter, Header, Query, UploadFile, File
from app.database import db
from app.utils.response import success, error
from app.config import config

router = APIRouter(prefix="/api/v1/admin", tags=["管理后台"])
OCR_SYSTEM_PROMPT = "你是一个专业的OCR文字识别助手。请识别用户上传图片中的所有文字内容，只返回识别出的文字，不要添加任何解释、注释或额外信息。如果图片中没有文字，请返回‘未识别到文字’。"
JWT_SECRET = "travel-recommend-admin-secret-2024"
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_HOURS = 8

def hash_pw(p: str) -> str:
    return hashlib.sha256(p.encode()).hexdigest()

def make_token(uid: int, name: str) -> str:
    return jwt.encode({"uid": uid, "name": name, "role": "admin",
        "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=JWT_EXPIRATION_HOURS),
        "iat": datetime.datetime.utcnow()}, JWT_SECRET, algorithm=JWT_ALGORITHM)

def require_admin(auth: str):
    """验证管理员身份"""
    if not auth:
        return None
    try:
        payload = jwt.decode(auth.replace("Bearer ", ""), JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload
    except:
        # 也兼容普通用户表的 admin 角色 token
        try:
            payload = jwt.decode(auth.replace("Bearer ", ""), "travel-recommend-secret-key-2024", algorithms=["HS256"])
            cursor = db.mysql.cursor()
            cursor.execute("SELECT id, username, role FROM users WHERE id=%s AND role='admin' AND status=1", (payload.get("user_id"),))
            user = cursor.fetchone()
            cursor.close()
            if user:
                return {"uid": user["id"], "name": user["username"], "role": "admin"}
        except:
            pass
        return None

def log_action(admin_id: int, admin_name: str, action: str, target_type: str, target_id=None, detail=None, ip=""):
    """记录操作日志"""
    try:
        c = db.mysql.cursor()
        c.execute("INSERT INTO operation_logs (admin_id, admin_name, action, target_type, target_id, detail, ip_address) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                  (admin_id, admin_name, action, target_type, target_id, json.dumps(detail, ensure_ascii=False) if detail else None, ip))
        db.mysql.commit()
        c.close()
    except:
        pass


# ==================== OCR 识别 ====================
@router.post("/ocr")
async def ocr_recognize(image: UploadFile = File(...), Authorization: str = Header(None)):
    admin = require_admin(Authorization)
    if not admin:
        return error(message="未授权", code=401)
    if not config.DEEPSEEK_API_KEY:
        return error(message="DeepSeek API 未配置", code=500)
    try:
        img_bytes = await image.read()
        img_b64 = base64.b64encode(img_bytes).decode("utf-8")
        ext = image.filename.rsplit(".", 1)[-1].lower() if "." in image.filename else "png"
        mime = f"image/{'jpeg' if ext in ('jpg','jpeg') else 'png' if ext == 'png' else ext}"
        data_url = f"data:{mime};base64,{img_b64}"

        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                "https://api.deepseek.com/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {config.DEEPSEEK_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": "deepseek-chat",
                    "messages": [
                        {"role": "system", "content": OCR_SYSTEM_PROMPT},
                        {"role": "user", "content": [
                            {"type": "text", "text": "识别这张图片中的所有文字"},
                            {"type": "image_url", "image_url": {"url": data_url}}
                        ]}
                    ],
                    "max_tokens": 1000,
                    "temperature": 0.1,
                    "stream": False,
                }
            )
            if resp.status_code != 200:
                return error(message=f"DeepSeek API 错误: {resp.status_code}", code=500)
            result = resp.json()
            text = result.get("choices", [{}])[0].get("message", {}).get("content", "").strip()
            if not text:
                text = "未识别到文字"
            log_action(admin["uid"], admin["name"], "ocr", "image", detail={"filename": image.filename})
            return success(data={"text": text, "filename": image.filename}, message="识别成功")
    except httpx.TimeoutException:
        return error(message="DeepSeek API 响应超时", code=500)
    except Exception as e:
        return error(message=f"OCR 识别失败: {str(e)[:100]}", code=500)

# ==================== 管理员登录 ====================
@router.post("/login")
async def admin_login(data: dict):
    username = data.get("username", "").strip()
    password = data.get("password", "")
    if not username or not password:
        return error(message="请输入用户名和密码", code=400)
    try:
        c = db.mysql.cursor()
        c.execute("SELECT id, username, password, nickname, role, status FROM users WHERE username=%s", (username,))
        u = c.fetchone()
        c.close()
        if not u:
            return error(message="账号不存在", code=401)
        if u["role"] != "admin":
            return error(message="无管理员权限", code=403)
        if u["status"] != 1:
            return error(message="账号已被禁用", code=403)
        if u["password"] != hash_pw(password):
            return error(message="密码错误", code=401)
        token = make_token(u["id"], u["username"])
        log_action(u["id"], u["username"], "login", "system", detail={"ip": data.get("ip","")})
        return success(data={"token": token, "user": {
            "id": u["id"], "username": u["username"], "nickname": u["nickname"] or "",
            "role": u["role"]
        }}, message="登录成功")
    except Exception as e:
        return error(message=str(e), code=500)

# ==================== 用户管理 ====================
@router.get("/users")
async def list_users(page: int = Query(1), size: int = Query(20), keyword: str = Query(""), Authorization: str = Header(None)):
    admin = require_admin(Authorization)
    if not admin: return error(message="未授权", code=401)
    try:
        c = db.mysql.cursor()
        where = "WHERE 1=1"
        params = []
        if keyword:
            where += " AND (username LIKE %s OR nickname LIKE %s)"
            params.extend([f"%{keyword}%", f"%{keyword}%"])
        c.execute(f"SELECT COUNT(*) as total FROM users {where}", params)
        total = c.fetchone()["total"]
        offset = (page-1)*size
        c.execute(f"SELECT id, username, nickname, email, avatar_url, gender, phone, role, status, created_at FROM users {where} ORDER BY id DESC LIMIT %s OFFSET %s", params + [size, offset])
        items = c.fetchall()
        c.close()
        return success(data={"total": total, "page": page, "page_size": size, "items": [{
            "id": r["id"], "username": r["username"], "nickname": r["nickname"] or "",
            "email": r["email"] or "", "avatar": r["avatar_url"] or "",
            "gender": r["gender"], "phone": r["phone"] or "",
            "role": r["role"], "status": r["status"],
            "created_at": r["created_at"].strftime("%Y-%m-%d %H:%M") if r["created_at"] else ""
        } for r in items]})
    except Exception as e:
        return error(message=str(e), code=500)

@router.put("/users/{uid}")
async def update_user(uid: int, data: dict, Authorization: str = Header(None)):
    admin = require_admin(Authorization)
    if not admin: return error(message="未授权", code=401)
    try:
        c = db.mysql.cursor()
        updates, params = [], []
        for field in ["nickname", "email", "phone", "gender", "role"]:
            if field in data and data[field] is not None:
                updates.append(f"{field}=%s")
                params.append(data[field])
        if updates:
            params.append(uid)
            c.execute(f"UPDATE users SET {','.join(updates)} WHERE id=%s", params)
            db.mysql.commit()
        c.close()
        log_action(admin["uid"], admin["name"], "update", "user", uid, detail=data)
        return success(message="更新成功")
    except Exception as e:
        return error(message=str(e), code=500)

@router.post("/users/{uid}/status")
async def toggle_user_status(uid: int, data: dict, Authorization: str = Header(None)):
    admin = require_admin(Authorization)
    if not admin: return error(message="未授权", code=401)
    status = data.get("status", 1)
    try:
        c = db.mysql.cursor()
        c.execute("UPDATE users SET status=%s WHERE id=%s", (status, uid))
        db.mysql.commit()
        c.close()
        log_action(admin["uid"], admin["name"], "update", "user", uid, detail={"status": status})
        return success(message="状态已更新")
    except Exception as e:
        return error(message=str(e), code=500)

@router.delete("/users/{uid}")
async def soft_delete_user(uid: int, Authorization: str = Header(None)):
    admin = require_admin(Authorization)
    if not admin: return error(message="未授权", code=401)
    try:
        c = db.mysql.cursor()
        c.execute("UPDATE users SET status=0 WHERE id=%s", (uid,))
        db.mysql.commit()
        c.close()
        log_action(admin["uid"], admin["name"], "delete", "user", uid)
        return success(message="已删除（软删除）")
    except Exception as e:
        return error(message=str(e), code=500)

# ==================== 景点管理 ====================
@router.get("/spots")
async def list_spots(page: int = Query(1), size: int = Query(20), keyword: str = Query(""), Authorization: str = Header(None)):
    admin = require_admin(Authorization)
    if not admin: return error(message="未授权", code=401)
    try:
        c = db.mysql.cursor()
        where, params = "WHERE 1=1", []
        if keyword:
            where += " AND (name LIKE %s OR city LIKE %s)"
            params.extend([f"%{keyword}%", f"%{keyword}%"])
        c.execute(f"SELECT COUNT(*) as total FROM spots {where}", params)
        total = c.fetchone()["total"]
        offset = (page-1)*size
        c.execute(f"SELECT id, name, city, tags, heat_score, status, created_at FROM spots {where} ORDER BY id DESC LIMIT %s OFFSET %s", params + [size, offset])
        items = c.fetchall()
        c.close()
        return success(data={"total": total, "page": page, "page_size": size, "items": [{
            "id": r["id"], "name": r["name"], "city": r["city"] or "",
            "tags": (r["tags"] or "").split(",") if r["tags"] else [],
            "heat_score": r["heat_score"], "status": r["status"],
            "created_at": r["created_at"].strftime("%Y-%m-%d") if r["created_at"] else ""
        } for r in items]})
    except Exception as e:
        return error(message=str(e), code=500)

@router.post("/spots")
async def create_spot(data: dict, Authorization: str = Header(None)):
    admin = require_admin(Authorization)
    if not admin: return error(message="未授权", code=401)
    try:
        c = db.mysql.cursor()
        c.execute("INSERT INTO spots (name, city, description, tags, heat_score, address, opening_hours) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                  (data["name"], data.get("city",""), data.get("description",""), data.get("tags",""),
                   data.get("heat_score",500), data.get("address",""), data.get("opening_hours","")))
        db.mysql.commit()
        sid = c.lastrowid
        c.close()
        log_action(admin["uid"], admin["name"], "create", "spot", sid, detail=data)
        return success(data={"id": sid}, message="创建成功")
    except Exception as e:
        return error(message=str(e), code=500)

@router.put("/spots/{sid}")
async def update_spot(sid: int, data: dict, Authorization: str = Header(None)):
    admin = require_admin(Authorization)
    if not admin: return error(message="未授权", code=401)
    try:
        c = db.mysql.cursor()
        updates, params = [], []
        for field in ["name","city","description","tags","image_url","buy_url","heat_score","address","opening_hours"]:
            if field in data:
                updates.append(f"{field}=%s")
                params.append(data[field])
        if updates:
            params.append(sid)
            c.execute(f"UPDATE spots SET {','.join(updates)} WHERE id=%s", params)
            db.mysql.commit()
        c.close()
        log_action(admin["uid"], admin["name"], "update", "spot", sid, detail=data)
        return success(message="更新成功")
    except Exception as e:
        return error(message=str(e), code=500)

@router.delete("/spots/{sid}")
async def soft_delete_spot(sid: int, Authorization: str = Header(None)):
    admin = require_admin(Authorization)
    if not admin: return error(message="未授权", code=401)
    try:
        c = db.mysql.cursor()
        c.execute("UPDATE spots SET status=0 WHERE id=%s", (sid,))
        db.mysql.commit(); c.close()
        log_action(admin["uid"], admin["name"], "delete", "spot", sid)
        return success(message="已删除（软删除）")
    except Exception as e:
        return error(message=str(e), code=500)

# ==================== 评论审核 ====================
@router.get("/comments")
async def list_comments(page: int = Query(1), size: int = Query(20), status: int = Query(None), Authorization: str = Header(None)):
    admin = require_admin(Authorization)
    if not admin: return error(message="未授权", code=401)
    try:
        c = db.mysql.cursor()
        where, params = "WHERE 1=1", []
        if status is not None:
            where += " AND c.status=%s"
            params.append(status)
        c.execute(f"SELECT COUNT(*) as total FROM comments c {where}", params)
        total = c.fetchone()["total"]
        offset = (page-1)*size
        c.execute(f"""SELECT c.id, c.spot_id, c.user_id, c.rating, c.content, c.likes, c.reply, c.status, c.created_at,
                   u.nickname, s.name as spot_name
                   FROM comments c LEFT JOIN users u ON c.user_id=u.id
                   LEFT JOIN spots s ON c.spot_id=s.id
                   {where} ORDER BY c.created_at DESC LIMIT %s OFFSET %s""", params + [size, offset])
        items = c.fetchall()
        c.close()
        return success(data={"total": total, "page": page, "page_size": size, "items": [{
            "id": r["id"], "spot_id": r["spot_id"], "spot_name": r["spot_name"] or "",
            "user": r["nickname"] or f"用户{r['user_id']}", "rating": float(r["rating"]),
            "content": r["content"], "likes": r["likes"], "reply": r["reply"],
            "status": r["status"],
            "created_at": r["created_at"].strftime("%Y-%m-%d %H:%M") if r["created_at"] else ""
        } for r in items]})
    except Exception as e:
        return error(message=str(e), code=500)

@router.post("/comments/{cid}/audit")
async def audit_comment(cid: int, data: dict, Authorization: str = Header(None)):
    admin = require_admin(Authorization)
    if not admin: return error(message="未授权", code=401)
    status = data.get("status", 1)
    try:
        c = db.mysql.cursor()
        # 先获取评论关联的景点ID，用于清除缓存
        c.execute("SELECT spot_id FROM comments WHERE id=%s", (cid,))
        comment = c.fetchone()
        spot_id = comment["spot_id"] if comment else None
        
        c.execute("UPDATE comments SET status=%s WHERE id=%s", (status, cid))
        db.mysql.commit(); c.close()
        
        # 清除该景点的 Redis 缓存，确保下次请求加载最新数据
        if spot_id:
            try:
                db.redis.delete(f"spot:{spot_id}")
            except Exception:
                pass
        
        log_action(admin["uid"], admin["name"], "update" if status==1 else "delete", "comment", cid, detail={"status": status})
        return success(message=f"评论已{'通过' if status==1 else '驳回'}")
    except Exception as e:
        return error(message=str(e), code=500)

# ==================== 操作日志 ====================
@router.get("/logs")
async def get_logs(page: int = Query(1), size: int = Query(50), Authorization: str = Header(None)):
    admin = require_admin(Authorization)
    if not admin: return error(message="未授权", code=401)
    try:
        c = db.mysql.cursor()
        c.execute("SELECT COUNT(*) as total FROM operation_logs")
        total = c.fetchone()["total"]
        offset = (page-1)*size
        c.execute("SELECT id, admin_id, admin_name, action, target_type, target_id, detail, ip_address, created_at FROM operation_logs ORDER BY id DESC LIMIT %s OFFSET %s", (size, offset))
        items = [{
            "id": r["id"], "admin_id": r["admin_id"], "admin_name": r["admin_name"],
            "action": r["action"], "target_type": r["target_type"],
            "target_id": r["target_id"],
            "detail": json.loads(r["detail"]) if r["detail"] else None,
            "ip": r["ip_address"] or "", "created_at": r["created_at"].strftime("%Y-%m-%d %H:%M:%S") if r["created_at"] else ""
        } for r in c.fetchall()]
        c.close()
        return success(data={"total": total, "page": page, "page_size": size, "items": items})
    except Exception as e:
        return error(message=str(e), code=500)
