import os
from typing import Optional

import httpx


class DeepSeekUnavailable(RuntimeError):
    pass


def _api_key() -> Optional[str]:
    return os.getenv("DEEPSEEK_API_KEY") or os.getenv("DEEPSEEK_KEY")


async def chat_with_deepseek(
    query: str = "",
    prompt: Optional[str] = None,
    system_prompt: Optional[str] = None,
    timeout: float = 20.0,
) -> str:
    api_key = _api_key()
    if not api_key:
        raise DeepSeekUnavailable("DeepSeek API Key 未配置")

    content = prompt or query
    if not content or not content.strip():
        raise DeepSeekUnavailable("DeepSeek 请求内容为空")

    base_url = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com").rstrip("/")
    model = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": system_prompt
                or "你是旅游问答助手，回答要准确、简洁，并避免编造无法确认的信息。",
            },
            {"role": "user", "content": content},
        ],
        "temperature": 0.4,
        "max_tokens": 800,
    }

    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(
                f"{base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json=payload,
            )
            response.raise_for_status()
            data = response.json()
    except httpx.TimeoutException as exc:
        raise DeepSeekUnavailable("DeepSeek 请求超时") from exc
    except httpx.HTTPError as exc:
        raise DeepSeekUnavailable(f"DeepSeek 请求失败：{exc}") from exc
    except ValueError as exc:
        raise DeepSeekUnavailable("DeepSeek 响应解析失败") from exc

    try:
        return data["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, TypeError) as exc:
        raise DeepSeekUnavailable("DeepSeek 响应缺少 answer 字段") from exc


async def generate_recommendation_answer(prompt: str) -> str:
    return await chat_with_deepseek(
        prompt=prompt,
        system_prompt="你是严谨的旅游推荐助手，只能基于用户提供的候选景点数据回答。",
    )
