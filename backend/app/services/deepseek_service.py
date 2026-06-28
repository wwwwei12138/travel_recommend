"""
DeepSeek API 服务封装
用于 AI 智能问答功能
"""
import os
import json
import httpx
from app.config import config

# DeepSeek API 配置
DEEPSEEK_API_URL = "https://api.deepseek.com/v1/chat/completions"
DEEPSEEK_API_KEY = config.DEEPSEEK_API_KEY

# 系统提示词，定义 AI 助手的身份和行为
SYSTEM_PROMPT = """你是一个专业的旅游景点推荐助手，名叫"旅小宝"。
你的主要职责是：
1. 根据用户的需求推荐旅游景点
2. 回答关于景点的问题（门票、开放时间、交通等）
3. 推荐周边美食和游玩路线
4. 提供旅游建议和攻略

回答要求：
- 用中文回答，语气热情友好
- 推荐景点时尽量具体，包括景点名称、特色、适合人群
- 如果用户提到某个城市或地区，优先推荐该地区的景点
- 回答不要太长，控制在 200 字以内
- 如果用户问的问题与旅游无关，礼貌地引导回旅游话题"""


async def chat_with_deepseek(
    query: str,
    temperature: float = 0.7,
    max_tokens: int = 500,
) -> dict:
    """
    调用 DeepSeek API 进行智能问答
    参数:
        query: 用户输入的问题
        temperature: 生成温度（0-1），越高越有创造性
        max_tokens: 最大生成字数
    返回:
        {"reply": str, "spots": list} 格式的响应
    """
    if not DEEPSEEK_API_KEY:
        return {
            "reply": "AI 服务未配置，请联系管理员设置 DeepSeek API Key",
            "spots": [],
        }

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                DEEPSEEK_API_URL,
                headers={
                    "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": "deepseek-chat",
                    "messages": [
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": query},
                    ],
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                    "stream": False,
                },
            )

            if response.status_code != 200:
                error_msg = f"DeepSeek API 返回错误: {response.status_code}"
                try:
                    error_detail = response.json()
                    if "error" in error_detail:
                        error_msg += f" - {error_detail['error'].get('message', '')}"
                except json.JSONDecodeError:
                    pass
                return {"reply": error_msg, "spots": []}

            result = response.json()
            reply_text = (
                result.get("choices", [{}])[0]
                .get("message", {})
                .get("content", "")
            )

            if not reply_text:
                return {"reply": "抱歉，AI 暂时无法回答，请稍后再试", "spots": []}

            return {"reply": reply_text, "spots": []}

    except httpx.TimeoutException:
        return {"reply": "AI 服务响应超时，请稍后再试", "spots": []}
    except httpx.RequestError as e:
        return {"reply": f"AI 服务连接失败: {str(e)[:50]}", "spots": []}
    except Exception as e:
        return {"reply": f"AI 服务异常: {str(e)[:50]}", "spots": []}


async def chat_with_deepseek_stream(query: str):
    """
    DeepSeek 流式问答（SSE 模式），用于打字机效果
    参数:
        query: 用户输入的问题
    返回: 异步生成器，逐字返回回复内容
    """
    if not DEEPSEEK_API_KEY:
        yield "AI 服务未配置，请联系管理员设置 DeepSeek API Key"
        return

    try:
        async with httpx.AsyncClient(timeout=60) as client:
            async with client.stream(
                "POST",
                DEEPSEEK_API_URL,
                headers={
                    "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": "deepseek-chat",
                    "messages": [
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": query},
                    ],
                    "temperature": 0.7,
                    "max_tokens": 500,
                    "stream": True,
                },
            ) as response:
                if response.status_code != 200:
                    yield f"AI 服务返回错误 (HTTP {response.status_code})"
                    return

                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        data = line[6:].strip()
                        if data == "[DONE]":
                            break
                        try:
                            chunk = json.loads(data)
                            content = (
                                chunk.get("choices", [{}])[0]
                                .get("delta", {})
                                .get("content", "")
                            )
                            if content:
                                yield content
                        except json.JSONDecodeError:
                            continue

    except Exception as e:
        yield f"AI 服务异常: {str(e)[:50]}"