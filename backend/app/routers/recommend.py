from fastapi import APIRouter, UploadFile, File, Form
from pydantic import BaseModel
from app.utils.response import success, error
from app.services.recommend_service import recommend_by_text as text_service
from app.services.recommend_service import recommend_by_image as image_service
from app.services.recommend_service import get_hot_spots


class TextQuery(BaseModel):
    query: str

router = APIRouter(prefix="/api/v1/recommend", tags=["推荐"])


@router.post("/by-image")
async def recommend_by_image_api(image: UploadFile = File(...)):
    """
    图像推荐接口
    用户上传景点图片，系统识别并推荐相似景点
    """
    # 1. 校验图片格式
    if image.content_type not in ["image/jpeg", "image/png", "image/jpg"]:
        return error(message="图片格式仅支持 jpg/png", code=400)
    
    # 2. 校验图片大小（限制4MB）
    content = await image.read()
    if len(content) > 4 * 1024 * 1024:
        return error(message="图片大小不能超过4MB", code=400)
    
    # 3. 调用推荐服务
    try:
        result = await image_service(content)
        if result is None:
            # 识别失败，返回热门景点
            return success(data={
                "recognized_spot": None,
                "confidence": 0,
                "recommendations": get_hot_spots(5)
            })
        return success(data=result)
    except Exception as e:
        return error(message=f"识别失败: {str(e)}", code=500)


@router.post("/by-text")
async def recommend_by_text_api(body: TextQuery):
    """
    文本推荐接口
    用户输入文字描述，系统分析偏好并推荐景点
    """
    # 1. 校验参数
    if not body.query or len(body.query.strip()) == 0:
        return error(message="查询内容不能为空", code=400)
    
    # 2. 调用推荐服务
    try:
        result = await text_service(body.query)
        return success(data=result)
    except Exception as e:
        return error(message=f"推荐失败: {str(e)}", code=500)