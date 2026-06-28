from typing import Optional, Any, List
from pydantic import BaseModel


class ResponseModel(BaseModel):
    """统一响应格式"""
    code: int
    message: str
    data: Optional[Any] = None


class SpotDetail(BaseModel):
    """景点详情"""
    id: int
    name: str
    city: Optional[str] = None
    description: Optional[str] = None
    image_url: Optional[str] = None
    tags: List[str] = []  # 改为数组
    buy_url: Optional[str] = None


class RecommendItem(BaseModel):
    """推荐项"""
    id: int
    name: str
    image_url: str
    description: str
    match_reason: str
    buy_url: str


class ImageRecommendData(BaseModel):
    """图像推荐响应数据"""
    recognized_spot: Optional[str] = None
    confidence: float
    recommendations: List[RecommendItem]


class TextRecommendData(BaseModel):
    """文本推荐响应数据"""
    extracted_keywords: List[str]
    sentiment: str  # positive/neutral/negative
    recommendations: List[RecommendItem]