"""
数据模型统一导出
"""
from .database import Base, engine, SessionLocal, get_db, init_db
from .spot import Spot
from .user import User
from .recommend_history import RecommendHistory
from .user_preference import UserPreference

__all__ = [
    "Base",
    "engine",
    "SessionLocal",
    "get_db",
    "init_db",
    "Spot",
    "User",
    "RecommendHistory",
    "UserPreference",
]