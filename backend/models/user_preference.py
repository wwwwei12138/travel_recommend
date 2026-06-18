"""
用户偏好表模型
"""
from sqlalchemy import Column, Integer, String, Float, Text
from .database import Base


class UserPreference(Base):
    """用户偏好表"""
    __tablename__ = "user_preferences"

    id = Column(Integer, primary_key=True, autoincrement=True, comment="记录ID")
    user_id = Column(Integer, index=True, comment="用户ID")
    preferred_tags = Column(String(500), comment="偏好标签（JSON数组，如 ['自然风光','历史']）")
    preferred_cities = Column(String(300), comment="偏好城市（逗号分隔）")
    price_min = Column(Float, default=0, comment="偏好价格区间-最低")
    price_max = Column(Float, default=9999, comment="偏好价格区间-最高")
    visit_count = Column(Integer, default=0, comment="浏览次数")
    last_visit_at = Column(String(30), comment="最近访问时间")
    created_at = Column(String(30), comment="创建时间")
    updated_at = Column(String(30), comment="更新时间")

    def to_dict(self):
        import json

        return {
            "id": self.id,
            "userId": self.user_id,
            "preferredTags": json.loads(self.preferred_tags) if self.preferred_tags else [],
            "preferredCities": self.preferred_cities.split(",") if self.preferred_cities else [],
            "priceMin": self.price_min,
            "priceMax": self.price_max,
            "visitCount": self.visit_count,
            "lastVisitAt": self.last_visit_at,
        }