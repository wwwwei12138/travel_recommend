from fastapi import APIRouter, UploadFile, File, Header
from app.database import db
from app.utils.response import success, error
import hashlib
import jwt
import datetime
import json
import os
import shutil
from app.config import config

router = APIRouter(prefix="/api/v1/user", tags=["用户"])

# JWT密钥
JWT_SECRET = "travel-recommend-secret-key-2024"
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_HOURS = 24

# 头像上传目录
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
AVATAR_DIR = os.path.join(BASE_DIR, "static", "avatars")
os.makedirs(AVATAR_DIR, exist_ok=True)


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


def generate_token(user_id: int, username: str) -> str:
    payload = {
        "user_id": user_id,
        "username": username,
        "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=JWT_EXPIRATION_HOURS),
        "iat": datetime.datetime.utcnow(),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)



def get_current_user_id(authorization: str = Header(None)):
    """从 Authorization header 获取当前用户ID（统一供其他路由导入）"""
    if not authorization:
        return None
    try:
        token = authorization.replace("Bearer ", "").strip()
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload.get("user_id")
    except Exception:
        return None


def get_user_from_token(token: str):
    """从token解析用户（简化版）"""
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload
    except Exception:
        return None


def format_user(user: dict) -> dict:
    return {
        "id": user["id"],
        "username": user["username"],
        "nickname": user.get("nickname", "") or "",
        "email": user.get("email", "") or "",
        "avatar": user.get("avatar_url", "") or "",
        "gender": user.get("gender", 0) or 0,
        "phone": user.get("phone", "") or "",
        "joinDate": user.get("created_at", "").strftime("%Y-%m-%d") if user.get("created_at") else "",
    }


@router.post("/register")
async def register(data: dict):
    """用户注册"""
    username = data.get("username", "").strip()
    password = data.get("password", "")
    nickname = data.get("nickname", username)
    email = data.get("email", "")

    if not username or not password:
        return error(message="用户名和密码不能为空", code=400)
    if len(username) < 4 or len(username) > 20:
        return error(message="用户名长度应为4-20位", code=400)
    if len(password) < 6:
        return error(message="密码长度不能少于6位", code=400)

    try:
        cursor = db.mysql.cursor()
        cursor.execute("SELECT id FROM users WHERE username = %s", (username,))
        if cursor.fetchone():
            cursor.close()
            return error(message="用户名已存在", code=400)

        hashed_pw = hash_password(password)
        cursor.execute(
            "INSERT INTO users (username, password, nickname, email) VALUES (%s, %s, %s, %s)",
            (username, hashed_pw, nickname, email),
        )
        db.mysql.commit()
        user_id = cursor.lastrowid
        cursor.close()

        token = generate_token(user_id, username)
        return success(
            data={
                "user": {
                    "id": user_id,
                    "username": username,
                    "nickname": nickname,
                    "email": email,
                    "avatar": "",
                    "gender": 0,
                    "phone": "",
                    "joinDate": datetime.date.today().strftime("%Y-%m-%d"),
                },
                "token": token,
            },
            message="注册成功",
        )
    except Exception as e:
        return error(message=str(e), code=500)


@router.post("/login")
async def login(data: dict):
    """用户登录"""
    username = data.get("username", "").strip()
    password = data.get("password", "")

    if not username or not password:
        return error(message="用户名和密码不能为空", code=400)

    try:
        cursor = db.mysql.cursor()
        cursor.execute(
            "SELECT id, username, password, nickname, email, avatar_url, gender, phone, created_at FROM users WHERE username = %s",
            (username,),
        )
        user = cursor.fetchone()
        cursor.close()

        if not user or user["password"] != hash_password(password):
            return error(message="用户名或密码错误", code=401)

        token = generate_token(user["id"], user["username"])
        return success(data={"user": format_user(user), "token": token}, message="登录成功")
    except Exception as e:
        return error(message=str(e), code=500)


@router.post("/update")
async def update_user_info(data: dict):
    """更新用户信息"""
    try:
        # 简化：从传入的token或直接使用id（开发用）
        user_id = data.get("user_id") or data.get("id")
        if not user_id:
            return error(message="缺少用户标识", code=400)

        nickname = data.get("nickname")
        email = data.get("email")
        # bio = data.get("bio")  # removed from schema
        gender = data.get("gender")
        phone = data.get("phone")
        # bg_image = data.get("bg_image")  # removed from schema

        cursor = db.mysql.cursor()
        updates = []
        params = []

        if nickname is not None:
            updates.append("nickname=%s")
            params.append(nickname)
        if email is not None:
            updates.append("email=%s")
            params.append(email)
        # bio field removed from schema
        if gender is not None:
            updates.append("gender=%s")
            params.append(gender)
        if phone is not None:
            updates.append("phone=%s")
            params.append(phone)
        # bg_image field removed from schema

        if updates:
            params.append(user_id)
            cursor.execute(f"UPDATE users SET {', '.join(updates)} WHERE id=%s", params)
            db.mysql.commit()

        # 返回更新后的用户信息
        cursor.execute(
            "SELECT id, username, nickname, email, avatar_url, gender, phone, created_at FROM users WHERE id=%s",
            (user_id,)
        )
        user = cursor.fetchone()
        cursor.close()

        return success(data=format_user(user), message="更新成功")
    except Exception as e:
        return error(message=str(e), code=500)


@router.post("/delete")
async def delete_account(data: dict):
    """注销账号（软删除用户数据）"""
    user_id = data.get("user_id") or data.get("id")
    if not user_id:
        return error(message="缺少用户标识", code=400)
    try:
        cursor = db.mysql.cursor()
        cursor.execute("UPDATE users SET status=0 WHERE id=%s", (user_id,))
        db.mysql.commit()
        cursor.close()
        return success(message="账号已注销")
    except Exception as e:
        return error(message=str(e), code=500)


@router.post("/upload-avatar")
async def upload_avatar(file: UploadFile = File(...), user_id: int = 0):
    """上传头像"""
    if not user_id:
        return error(message="缺少用户ID", code=400)

    try:
        # 生成文件名
        ext = os.path.splitext(file.filename)[1] or ".jpg"
        filename = f"avatar_{user_id}{ext}"
        filepath = os.path.join(AVATAR_DIR, filename)

        # 保存文件
        with open(filepath, "wb") as f:
            shutil.copyfileobj(file.file, f)

        avatar_url = f"http://localhost:8000/static/avatars/{filename}"

        # 更新数据库
        cursor = db.mysql.cursor()
        cursor.execute("UPDATE users SET avatar_url=%s WHERE id=%s", (avatar_url, user_id))
        db.mysql.commit()
        cursor.close()

        return success(data={"avatar": avatar_url}, message="头像上传成功")
    except Exception as e:
        return error(message=str(e), code=500)


@router.get("/info")
async def get_user_info(Authorization: str = Header(None)):
    """获取当前登录用户信息"""
    user_id = get_current_user_id(Authorization)
    if not user_id:
        return error(message="未登录或token已过期", code=401)
    try:
        cursor = db.mysql.cursor()
        cursor.execute(
            "SELECT id, username, nickname, email, avatar_url, gender, phone, created_at FROM users WHERE id=%s AND status=1",
            (user_id,)
        )
        user = cursor.fetchone()
        cursor.close()
        if not user:
            return error(message="用户不存在", code=404)
        return success(data=format_user(user))
    except Exception as e:
        return error(message=str(e), code=500)


@router.get("/stats/{user_id}")
async def get_user_stats(user_id: int):
    """获取用户统计数据"""
    try:
        cursor = db.mysql.cursor()

        # 评论数（查询用户自己发表的评论）
        comments_cnt = 0
        try:
            cursor.execute("SELECT COUNT(*) as cnt FROM comments WHERE user_id=%s OR username IN (SELECT nickname FROM users WHERE id=%s)", (user_id, user_id))
            row = cursor.fetchone()
            comments_cnt = row["cnt"] if row else 0
        except Exception:
            comments_cnt = 0

        # 浏览历史数
        history_cnt = 0
        try:
            cursor.execute("SELECT COUNT(*) as cnt FROM view_history WHERE user_id=%s", (user_id,))
            row = cursor.fetchone()
            history_cnt = row["cnt"] if row else 0
        except Exception:
            # 表可能不存在，使用localStorage方式统计
            history_cnt = 0

        # 收藏数
        favorites_cnt = 0
        try:
            cursor.execute("SELECT COUNT(*) as cnt FROM favorites WHERE user_id=%s", (user_id,))
            row = cursor.fetchone()
            favorites_cnt = row["cnt"] if row else 0
        except Exception:
            favorites_cnt = 0

        cursor.close()

        # 计算等级（基于评论数）
        level = 1
        if comments_cnt >= 50:
            level = 5
        elif comments_cnt >= 20:
            level = 4
        elif comments_cnt >= 10:
            level = 3
        elif comments_cnt >= 5:
            level = 2

        return success(data={
            "comments_count": comments_cnt,
            "history_count": history_cnt,
            "favorites_count": favorites_cnt,
            "level": level,
        })
    except Exception as e:
        # 即使失败也返回默认数据，不影响页面显示
        return success(data={
            "comments_count": 0,
            "history_count": 0,
            "favorites_count": 0,
            "level": 1,
        })

