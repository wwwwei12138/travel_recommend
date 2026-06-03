from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# 创建 FastAPI 实例（变量名必须是 app）
app = FastAPI(
    title="旅游景点智能推荐系统",
    description="基于图像识别与自然语言处理的旅游景点智能推荐系统",
    version="1.0.0"
)

# 配置跨域（允许前端调用）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 测试接口
@app.get("/")
def root():
    return {"message": "旅游推荐系统API已启动"}

# 健康检查接口
@app.get("/health")
def health():
    return {"status": "ok"}