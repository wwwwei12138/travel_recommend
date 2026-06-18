from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from config import config

# 创建数据库引擎（pymysql 同步驱动）
engine = create_engine(
    config.DATABASE_URL,
    pool_size=10,              # 连接池大小
    max_overflow=20,           # 最大溢出连接数
    pool_pre_ping=True,        # 连接前检查是否有效
    echo=config.DEBUG,         # SQL 日志（仅调试模式开启）
)

# 创建会话工厂
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# ORM 模型基类
Base = declarative_base()


def get_db():
    """FastAPI 依赖注入：获取数据库会话"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """初始化数据库：创建所有表"""
    # 延迟导入，避免循环导入
    from models.spot import Spot
    from models.user import User
    from models.recommend_history import RecommendHistory
    from models.user_preference import UserPreference

    Base.metadata.create_all(bind=engine)