from typing import Optional

from fastapi import APIRouter, File, UploadFile
from pydantic import BaseModel, Field

from app.services.recommend_orchestrator import smart_recommend
from app.services.recommend_service import (
    get_hot_spots,
    recommend_by_image as image_service,
    recommend_by_text as text_service,
)
from app.utils.response import error, success


class TextQuery(BaseModel):
    query: str = Field(default="")
    top_n: Optional[int] = Field(default=5, ge=1, le=50)


router = APIRouter(prefix="/api/v1/recommend", tags=["推荐"])


@router.post("/by-image")
async def recommend_by_image_api(image: UploadFile = File(...)):
    """图像推荐接口：识别景点图片并推荐相似景点。"""
    if image.content_type not in ["image/jpeg", "image/png", "image/jpg"]:
        return error(message="图片格式仅支持 jpg/png", code=400)

    content = await image.read()
    if len(content) > 4 * 1024 * 1024:
        return error(message="图片大小不能超过4MB", code=400)

    try:
        result = await image_service(content)
        if result is None:
            return success(
                data={
                    "recognized_spot": None,
                    "confidence": 0,
                    "recommendations": get_hot_spots(5),
                }
            )
        return success(data=result)
    except Exception as exc:
        return error(message=f"识别失败: {str(exc)}", code=500)


@router.post("/by-text")
async def recommend_by_text_api(body: TextQuery):
    """纯 NLP 文本推荐接口，不调用 DeepSeek。"""
    query = (body.query or "").strip()
    if not query:
        return error(message="查询内容不能为空", code=400)

    try:
        result = await text_service(query, top_n=body.top_n or 5)
        return success(data=result, message=result.get("message", "success"))
    except Exception as exc:
        return error(message=f"推荐失败: {str(exc)}", code=500)


@router.post("/smart")
async def smart_recommend_api(body: TextQuery):
    """智能推荐接口：NLP 选候选，DeepSeek 仅负责总结表达。"""
    query = (body.query or "").strip()
    if not query:
        return error(message="查询内容不能为空", code=400)

    try:
        result = await smart_recommend(query=query, top_n=body.top_n or 5)
        return success(data=result, message=result.get("message", "success"))
    except Exception as exc:
        return error(message=f"智能推荐失败: {str(exc)}", code=500)
