import json, requests, base64, os
from fastapi import APIRouter, UploadFile, File, Form
from app.utils.response import success, error

router = APIRouter(prefix="/api/v1", tags=["AI服务"])

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_URL = "https://api.deepseek.com/v1/chat/completions"

def call_deepseek(messages, max_tokens=1000):
    if not DEEPSEEK_API_KEY:
        return None
    try:
        resp = requests.post(DEEPSEEK_URL,
            headers={"Authorization": f"Bearer {DEEPSEEK_API_KEY}", "Content-Type": "application/json"},
            json={"model": "deepseek-chat", "messages": messages, "max_tokens": max_tokens, "temperature": 0.7},
            timeout=30
        )
        if resp.status_code == 200:
            r = resp.json()
            return {"reply": r["choices"][0]["message"]["content"], "token_usage": r.get("usage", {})}
    except:
        pass
    return None

@router.post("/chat")
async def ai_chat(query: str = Form(None), history: str = Form(None)):
    if not query:
        return error(message="问题不能为空", code=400)
    messages = [{"role": "system", "content": "你是一个专业的旅游助手，帮助用户解答关于旅游景点、路线、美食等方面的问题。回答要简洁、准确、有用。"}]
    if history:
        try: messages.extend(json.loads(history))
        except: pass
    messages.append({"role": "user", "content": query})
    result = call_deepseek(messages)
    if result:
        return success(data={"reply": result["reply"], "token_usage": result["token_usage"]})
    return success(data={"reply": f"您好！关于「{query}」的问题，建议您查看系统推荐的热门景点或使用文本推荐功能。如需更智能的回答，请配置DeepSeek API Key。", "token_usage": {}})

@router.post("/moderate")
async def moderate_content(content: str = Form(None)):
    if not content:
        return error(message="内容不能为空", code=400)
    messages = [{"role": "system", "content": "你是一个内容安全审核助手。请判断用户输入的内容是否安全。如果违规返回unsafe并说明原因；如果安全返回normal。"}, {"role": "user", "content": f"请审核以下内容：{content}"}]
    result = call_deepseek(messages, 200)
    if result:
        reply = result["reply"]
        if "unsafe" in reply.lower() or "违规" in reply:
            return success(data={"safe": False, "label": "unsafe", "reason": reply})
        return success(data={"safe": True, "label": "normal", "reason": None})
    unsafe_kw = ["色情","暴力","赌博","毒品","枪支","反动","分裂","恐怖"]
    for kw in unsafe_kw:
        if kw in content:
            return success(data={"safe": False, "label": "unsafe", "reason": f"包含敏感词: {kw}"})
    return success(data={"safe": True, "label": "normal", "reason": None})

@router.post("/ocr/parse")
async def ocr_parse(image: UploadFile = File(...)):
    if image.content_type not in ["image/jpeg", "image/png", "image/jpg"]:
        return error(message="图片格式仅支持 jpg/png", code=400)
    content = await image.read()
    if len(content) > 10 * 1024 * 1024:
        return error(message="图片大小不能超过10MB", code=400)
    image_b64 = base64.b64encode(content).decode("utf-8")
    messages = [{"role": "system", "content": "你是一个OCR文字识别助手。请从用户提供的图片中识别并提取所有文字内容。只返回识别出的文字。"}, {"role": "user", "content": f"![image](data:{image.content_type};base64,{image_b64})"}]
    result = call_deepseek(messages, 500)
    if result:
        return success(data={"text": result["reply"], "confidence": 0.85})
    return success(data={"text": "OCR服务暂不可用，请配置DeepSeek API Key。", "confidence": 0})
