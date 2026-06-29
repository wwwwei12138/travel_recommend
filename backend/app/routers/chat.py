"""
AI 智能问答路由
调用 DeepSeek API 实现智能问答
"""
from fastapi import APIRouter, UploadFile, File
from pydantic import BaseModel
from app.utils.response import success, error
import base64, httpx
from app.config import config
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

OCR_SYSTEM_PROMPT = "你是一个专业的OCR文字识别助手。请识别用户上传图片中的所有文字内容，只返回识别出的文字，不要添加任何解释或者额外信息。"

@router.post("/ocr")
async def ocr_recognize(image: UploadFile = File(...)):
    if not config.DEEPSEEK_API_KEY:
        return error(message="DeepSeek API not configured", code=500)
    try:
        img_bytes = await image.read()
        img_b64 = base64.b64encode(img_bytes).decode("utf-8")
        ext = image.filename.rsplit(".", 1)[-1].lower() if "." in image.filename else "png"
        mime = "image/jpeg" if ext in ("jpg","jpeg") else "image/png"
        data_url = f"data:{mime};base64,{img_b64}"
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                "https://api.deepseek.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {config.DEEPSEEK_API_KEY}", "Content-Type": "application/json"},
                json={"model": "deepseek-chat", "messages": [
                    {"role": "system", "content": OCR_SYSTEM_PROMPT},
                    {"role": "user", "content": [{"type": "text", "text": "识别图片中的文字"}, {"type": "image_url", "image_url": {"url": data_url}}]}
                ], "max_tokens": 1000, "temperature": 0.1, "stream": False}
            )
            if resp.status_code != 200:
                return error(message=f"DeepSeek error: {resp.status_code}", code=500)
            result = resp.json()
            text = result.get("choices",[{}])[0].get("message",{}).get("content","").strip()
            if not text: text = "No text found"
            return success(data={"text": text, "filename": image.filename}, message="OK")
    except Exception as e:
        return error(message=f"OCR failed: {str(e)[:100]}", code=500)
