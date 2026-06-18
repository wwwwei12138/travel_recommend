"""
用户数据表模型
"""
from sqlalchemy import Column, Integer, String, Float, DateTime, func
from .database import Base


class User(Base):
    """用户表"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True, comment="用户ID")
    open_id = Column(String(100), unique=True, index=True, comment="小程序/公众号OpenID")
    nickname = Column(String(50), comment="昵称")
    avatar_url = Column(String(500), comment="头像URL")
    phone = Column(String(20), comment="手机号")
    gender = Column(Integer, default=0, comment="性别：0-未知，1-男，2-女")
    city = Column(String(50), comment="所在城市")
    status = Column(Integer, default=1, comment="状态：1-正常，0-禁用")
    created_at = Column(String(30), comment="创建时间")
    updated_at = Column(String(30), comment="更新时间")

    def to_dict(self):
        return {
            "id": self.id,
            "openId": self.open_id,
            "nickname": self.nickname,
            "avatarUrl": self.avatar_url,
            "phone": self.phone,
            "gender": self.gender,
            "city": self.city,
        }