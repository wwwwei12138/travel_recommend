from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api import chat, image, recommend, spot, text
from models import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期：启动时初始化数据库"""
    try:
        init_db()
    except Exception as exc:
        print(f"数据库初始化失败，已跳过建表：{exc}")
    yield



# 创建 FastAPI 实例（变量名必须是 app）
app = FastAPI(lifespan=lifespan)

app.include_router(image.router, prefix="/api/v1", tags="Image")
app.include_router(spot.router, prefix="/api/v1")
app.include_router(text.router, prefix="/api/v1")
app.include_router(recommend.router, prefix="/api/v1")
app.include_router(chat.router, prefix="/api/v1")


# 配置跨域（允许前端调用）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 测试接口
@app.get("/api/v1")
def api_v1():
    return {"message":"v1 running"}

@app.get("/")
def root():
    return {"message": "旅游推荐系统API已启动"}

# 健康检查接口
@app.get("/health")
def health():
    return {"status": "ok"}
