from typing import Optional

from fastapi import APIRouter
from pydantic import BaseModel, Field

try:
    from services.deepseek_service import DeepSeekUnavailable, chat_with_deepseek
    from utils.response_utils import error_response, success_response
except ImportError:  # pragma: no cover
    from backend.services.deepseek_service import DeepSeekUnavailable, chat_with_deepseek
    from backend.utils.response_utils import error_response, success_response


router = APIRouter(prefix="/chat", tags=["Chat"])


class ChatQuery(BaseModel):
    query: str = Field(default="")
    prompt: Optional[str] = Field(default=None)


@router.post("")
async def chat_api(body: ChatQuery):
    query = (body.query or "").strip()
    prompt = (body.prompt or "").strip()
    content = prompt or query
    if not content:
        return error_response("查询内容不能为空", code=400)

    try:
        answer = await chat_with_deepseek(query=query, prompt=prompt or None)
    except DeepSeekUnavailable as exc:
        return error_response(
            str(exc),
            code=503,
            data={
                "query": content,
                "answer": "AI 问答暂不可用，请稍后重试。",
                "ai_status": "fallback",
            },
        )

    return success_response(
        {
            "query": content,
            "answer": answer,
            "ai_answer": answer,
            "ai_status": "ok",
        },
        "success",
    )
