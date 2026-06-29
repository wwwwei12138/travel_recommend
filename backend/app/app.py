from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.routers import spot, recommend, chat, user, history, admin, ai_service, favorite, ugc
from app.database import db
from app.services.recommend_service import init_tfidf
import os

# 创建FastAPI应用
app = FastAPI(
    title="旅游景点智能推荐系统",
    description="基于图像识别与自然语言处理的旅游景点智能推荐系统",
    version="1.0.0"
)

# 配置CORS（允许前端跨域请求）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 开发环境允许所有源，生产环境需限制
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 挂载静态文件目录，用于提供景点图片
static_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static")
os.makedirs(os.path.join(static_dir, "images"), exist_ok=True)
app.mount("/static", StaticFiles(directory=static_dir), name="static")

# 注册路由
app.include_router(spot.router)
app.include_router(recommend.router)
app.include_router(chat.router)
app.include_router(user.router)
app.include_router(history.router)
app.include_router(admin.router)
app.include_router(ai_service.router)
app.include_router(favorite.router)
app.include_router(ugc.router)


@app.on_event("startup")
async def startup():
    """应用启动时初始化"""
    init_tfidf()  # 初始化推荐模型；数据库不可用时服务仍可启动
    print("✅ 推荐模型初始化流程完成")


@app.on_event("shutdown")
async def shutdown():
    """应用关闭时释放数据库连接"""
    try:
        db.close_mysql()
    except Exception:
        pass
    try:
        db.close_redis()
    except Exception:
        pass


@app.get("/")
async def root():
    """健康检查"""
    return {"status": "ok", "message": "旅游推荐系统运行中"}


@app.get("/health")
async def health_check():
    """健康检查（含数据库状态）"""
    health_status = {
        "status": "healthy",
        "mysql": "ok",
        "redis": "ok"
    }
    
    # 检查MySQL
    try:
        cursor = db.mysql.cursor()
        cursor.execute("SELECT 1")
        cursor.close()
    except Exception as e:
        health_status["mysql"] = f"error: {str(e)}"
        health_status["status"] = "unhealthy"
    
    # 检查Redis
    try:
        db.redis.ping()
    except Exception as e:
        health_status["redis"] = f"error: {str(e)}"
        health_status["status"] = "unhealthy"
    
    return health_status
