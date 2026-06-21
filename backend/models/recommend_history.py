"""
推荐历史记录表模型
"""
from sqlalchemy import Column, Integer, String, Float, Text, DateTime, func
from .database import Base


class RecommendHistory(Base):
    """推荐历史表"""
    __tablename__ = "recommend_histories"

    id = Column(Integer, primary_key=True, autoincrement=True, comment="记录ID")
    user_id = Column(Integer, index=True, comment="用户ID")
    recommend_type = Column(String(20), comment="推荐类型：image-图片识别, text-文本搜索")
    keyword = Column(String(200), comment="搜索关键词（文本推荐时）")
    image_url = Column(String(500), comment="上传图片URL（图片识别时）")
    result_spot_ids = Column(String(500), comment="推荐结果景点ID列表（逗号分隔）")
    result_names = Column(String(500), comment="推荐结果景点名称（逗号分隔）")
    status = Column(Integer, default=1, comment="状态：1-正常，0-删除")
    created_at = Column(String(30), comment="创建时间")

    def to_dict(self):
        return {
            "id": self.id,
            "userId": self.user_id,
            "recommendType": self.recommend_type,
            "keyword": self.keyword,
            "imageUrl": self.image_url,
            "resultSpotIds": self.result_spot_ids,
            "resultNames": self.result_names,
            "createdAt": self.created_at,
        }