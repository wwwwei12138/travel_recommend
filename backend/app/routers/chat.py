"""
AI 智能问答路由
调用 DeepSeek API 实现智能问答，集成 NLP 意图分析增强
"""
from fastapi import APIRouter, UploadFile, File
from pydantic import BaseModel
from app.utils.response import success, error
from app.services.ai_chat_service import ai_chat_with_nlp

router = APIRouter(prefix="/api/v1", tags=["AI问答"])


class ChatQuery(BaseModel):
    query: str


@router.post("/chat")
async def ai_chat(body: ChatQuery):
    """
    AI 智能问答接口
    集成了 NLP 意图分析：
    - 如果用户的问题与旅游相关（命中 NLP 意图词库），
      则使用 NLP 分析结果包装成增强提示词再交给 AI 回答
    - 如果与旅游无关，则直接传递给 AI
    """
    query = body.query.strip()
    if not query:
        return error(message="请输入您的问题", code=400)

    try:
        result = await ai_chat_with_nlp(query)
        return success(data=result)
    except Exception as e:
        return error(message=f"AI 服务异常: {str(e)}", code=500)
