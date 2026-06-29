import json, requests, base64, os, time
from fastapi import APIRouter, UploadFile, File, Form
from app.utils.response import success, error
from app.config import config

router = APIRouter(prefix="/api/v1", tags=["AI服务"])

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_URL = "https://api.deepseek.com/v1/chat/completions"

# ============ 百度OCR ============
_baidu_ocr_token = None
_baidu_ocr_token_expires = 0

def get_baidu_ocr_token():
    global _baidu_ocr_token, _baidu_ocr_token_expires
    if _baidu_ocr_token and time.time() < _baidu_ocr_token_expires - 300:
        return _baidu_ocr_token
    try:
        resp = requests.post("https://aip.baidubce.com/oauth/2.0/token",
            params={"grant_type": "client_credentials", "client_id": config.BAIDU_OCR_API_KEY,
                    "client_secret": config.BAIDU_OCR_SECRET_KEY}, timeout=10)
        data = resp.json()
        if "access_token" in data:
            _baidu_ocr_token = data["access_token"]
            _baidu_ocr_token_expires = time.time() + data.get("expires_in", 2592000)
            return _baidu_ocr_token
    except:
        pass
    return None

def baidu_ocr(image_bytes: bytes) -> str:
    token = get_baidu_ocr_token()
    if not token:
        return None
    try:
        img_b64 = base64.b64encode(image_bytes).decode("utf-8")
        resp = requests.post("https://aip.baidubce.com/rest/2.0/ocr/v1/general_basic",
            params={"access_token": token}, data={"image": img_b64},
            headers={"Content-Type": "application/x-www-form-urlencoded"}, timeout=15)
        result = resp.json()
        if "words_result" in result:
            texts = [w["words"] for w in result["words_result"]]
            return "\n".join(texts) if texts else None
    except:
        pass
    return None


def call_deepseek(messages, max_tokens=1000):
    if not DEEPSEEK_API_KEY:
        return None
    try:
        resp = requests.post(DEEPSEEK_URL,
            headers={"Authorization": f"Bearer {DEEPSEEK_API_KEY}", "Content-Type": "application/json"},
            json={"model": "deepseek-chat", "messages": messages, "max_tokens": max_tokens, "temperature": 0.7},
            timeout=30)
        if resp.status_code == 200:
            r = resp.json()
            return {"reply": r["choices"][0]["message"]["content"], "token_usage": r.get("usage", {})}
    except:
        pass
    return None


async def _do_ocr(image: UploadFile):
    """OCR识别：百度OCR提取文字 + DeepSeek分析"""
    if image.content_type not in ["image/jpeg", "image/png", "image/jpg"]:
        return error(message="图片格式仅支持 jpg/png", code=400)
    content = await image.read()
    if len(content) > 10 * 1024 * 1024:
        return error(message="图片大小不能超过10MB", code=400)

    ocr_text = baidu_ocr(content)
    if not ocr_text:
        return success(data={"reply": "未识别到图片中的文字，请尝试上传更清晰的图片", "confidence": 0})

    prompt = f"""用户上传了一张图片，OCR识别出的文字内容如下：

{ocr_text}

请根据以上文字内容进行分析和回复：
1. 如果是旅游相关（景点名称、地点、路线、美食等），请做旅游推荐或回答问题
2. 如果是其他内容，先告诉用户识别出了什么文字，再给出解释或建议
3. 请用热情友好的语气回复"""

    messages = [
        {"role": "system", "content": "你是旅小宝，一个智能旅游助手。你通过分析用户图片中的文字来提供帮助。"},
        {"role": "user", "content": prompt}
    ]
    result = call_deepseek(messages, 800)
    if result:
        return success(data={"reply": result["reply"], "confidence": 0.85})
    return success(data={"reply": f"识别到以下文字：\n{ocr_text}", "confidence": 0.85})

@router.post("/ocr")
async def ocr_home(image: UploadFile = File(...)):
    """首页OCR识别接口（Home.vue调用）"""
    return await _do_ocr(image)

@router.post("/ocr/parse")
async def ocr_parse(image: UploadFile = File(...)):
    """OCR解析接口"""
    return await _do_ocr(image)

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
