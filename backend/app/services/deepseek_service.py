"""
DeepSeek API 服务封装。

普通 /chat 保持原有返回格式：{"reply": str, "spots": list}。
智能推荐编排使用 generate_recommendation_answer(prompt)，只返回自然语言总结。
"""

import json
import os
from typing import Optional

import httpx

from app.config import config


DEEPSEEK_API_URL = os.getenv("DEEPSEEK_API_URL", "https://api.deepseek.com/v1/chat/completions")
DEEPSEEK_API_KEY = config.DEEPSEEK_API_KEY or os.getenv("DEEPSEEK_KEY", "")
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

SYSTEM_PROMPT = """你是一个专业的旅游景点推荐助手，名叫"旅小宝"。
你的主要职责是：
1. 根据用户的需求推荐旅游景点
2. 回答关于景点的问题
3. 推荐周边美食和游玩路线
4. 提供旅游建议和攻略

回答要求：
- 用中文回答，语气热情友好
- 回答不要太长，控制在 200 字以内
- 如果用户问的问题与旅游无关，礼貌地引导回旅游话题"""

RECOMMENDATION_SYSTEM_PROMPT = "你是严谨的旅游推荐助手，只能基于用户提供的候选景点数据回答。"


class DeepSeekUnavailable(RuntimeError):
    pass


async def _request_deepseek(
    prompt: str,
    system_prompt: str,
    temperature: float = 0.7,
    max_tokens: int = 500,
    timeout: float = 30,
) -> str:
    if not DEEPSEEK_API_KEY:
        raise DeepSeekUnavailable("DeepSeek API Key 未配置")

    if not prompt or not prompt.strip():
        raise DeepSeekUnavailable("DeepSeek 请求内容为空")

    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(
                DEEPSEEK_API_URL,
                headers={
                    "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": DEEPSEEK_MODEL,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": prompt},
                    ],
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                    "stream": False,
                },
            )
            response.raise_for_status()
            result = response.json()
    except httpx.TimeoutException as exc:
        raise DeepSeekUnavailable("DeepSeek 请求超时") from exc
    except httpx.HTTPError as exc:
        raise DeepSeekUnavailable(f"DeepSeek 请求失败：{exc}") from exc
    except ValueError as exc:
        raise DeepSeekUnavailable("DeepSeek 响应解析失败") from exc

    reply_text = result.get("choices", [{}])[0].get("message", {}).get("content", "")
    if not reply_text:
        raise DeepSeekUnavailable("DeepSeek 响应缺少 answer 字段")
    return reply_text.strip()


async def chat_with_deepseek(
    query: str,
    temperature: float = 0.7,
    max_tokens: int = 500,
) -> dict:
    try:
        reply = await _request_deepseek(
            prompt=query,
            system_prompt=SYSTEM_PROMPT,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return {"reply": reply, "spots": []}
    except DeepSeekUnavailable as exc:
        return {"reply": str(exc), "spots": []}


async def generate_recommendation_answer(prompt: str) -> str:
    return await _request_deepseek(
        prompt=prompt,
        system_prompt=RECOMMENDATION_SYSTEM_PROMPT,
        temperature=0.4,
        max_tokens=800,
        timeout=20,
    )


async def chat_with_deepseek_stream(query: str):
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
                    "model": DEEPSEEK_MODEL,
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
                            content = chunk.get("choices", [{}])[0].get("delta", {}).get("content", "")
                            if content:
                                yield content
                        except json.JSONDecodeError:
                            continue
    except Exception as exc:
        yield f"AI 服务异常: {str(exc)[:50]}"
