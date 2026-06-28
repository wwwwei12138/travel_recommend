"""
AI 智能问答路由
调用 DeepSeek API 实现智能问答
"""
from fastapi import APIRouter
from pydantic import BaseModel
from app.utils.response import success, error
from app.services.deepseek_service import chat_with_deepseek

router = APIRouter(prefix="/api/v1", tags=["AI问答"])


class ChatQuery(BaseModel):
    query: str


@router.post("/chat")
async def ai_chat(body: ChatQuery):
    """
    AI 智能问答接口
    用户输入任意问题，AI 进行智能回答
    """
    query = body.query.strip()
    if not query:
        return error(message="请输入您的问题", code=400)

    try:
        result = await chat_with_deepseek(query)
        return success(data=result)
    except Exception as e:
        return error(message=f"AI 服务异常: {str(e)}", code=500)