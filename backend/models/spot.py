"""
景点数据表模型
"""
from sqlalchemy import Column, Integer, String, Float, Text
from .database import Base


class Spot(Base):
    """景点表"""
    __tablename__ = "spots"

    id = Column(Integer, primary_key=True, autoincrement=True, comment="景点ID")
    name = Column(String(100), nullable=False, index=True, comment="景点名称")
    city = Column(String(50), comment="所在城市")
    description = Column(Text, comment="景点详细介绍")
    intro = Column(String(300), comment="景点简介（短描述）")
    image_url = Column(String(500), comment="封面图片URL")
    tags = Column(String(500), comment="标签（JSON数组字符串，如 ['历史','文化']）")
    rating = Column(Float, default=0.0, comment="评分")
    reviews = Column(Integer, default=0, comment="评论数")
    price = Column(Float, default=0.0, comment="门票价格，0表示免费")
    address = Column(String(300), comment="详细地址")
    opening_hours = Column(String(200), comment="开放时间")
    buy_url = Column(String(500), comment="门票购买链接")
    status = Column(Integer, default=1, comment="状态：1-正常，0-下架")
    created_at = Column(String(30), comment="创建时间")
    updated_at = Column(String(30), comment="更新时间")

    def to_dict(self):
        """转换为字典（便于序列化返回给前端）"""
        import json

        return {
            "id": self.id,
            "name": self.name,
            "city": self.city,
            "description": self.description,
            "intro": self.intro,
            "imageUrl": self.image_url,
            "tags": json.loads(self.tags) if self.tags else [],
            "rating": self.rating,
            "reviews": self.reviews,
            "price": self.price,
            "address": self.address,
            "openingHours": self.opening_hours,
            "buyUrl": self.buy_url,
        }