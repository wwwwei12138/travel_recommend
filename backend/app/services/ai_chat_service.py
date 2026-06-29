"""
AI 智能问答服务
集成 NLP 分析，对旅游相关问题进行意图增强后再交给 AI 回答
"""
import logging
from typing import Dict, Any

from app.services.deepseek_service import chat_with_deepseek
from nlp.text_matcher import analyze_query as nlp_analyze_query

logger = logging.getLogger(__name__)


def _is_tourism_related(nlp_result: Dict[str, Any]) -> bool:
    """
    判断用户问题是否包含旅游相关意图
    NLP 模块的意图词库本身就是旅游领域词库，
    只要 extract_intent 返回了非空意图就说明命中旅游关键词
    """
    intents = nlp_result.get("intents") or {}
    keywords = nlp_result.get("keywords") or []

    # 有意图命中 => 包含旅游相关词
    if intents:
        return True
    # 有提取到关键词 => 可能包含景点等
    if keywords:
        return True
    return False


def _build_tourism_prompt(query: str, nlp_result: Dict[str, Any]) -> str:
    """
    旅游相关问题 → 用 NLP 分析结果包装成增强提示词
    """
    intents = nlp_result.get("intents") or {}
    keywords = nlp_result.get("keywords") or []
    main_intent_name = nlp_result.get("main_intent_name", "通用")

    # 构建意图描述
    intent_parts = []
    intent_name_map = {
        "climate": "气候天气", "crowd": "人流量",
        "scenery": "风景", "culture": "文化历史",
        "activity": "活动", "season": "季节",
        "audience": "人群",
    }
    for cat_id, score in intents.items():
        name = intent_name_map.get(cat_id, cat_id)
        intent_parts.append(f"{name}({score})")

    prompt = (
        f'你是一个专业的旅游推荐助手"旅小宝"，请根据以下分析回答用户问题。\n\n'
        f"用户问题：{query}\n\n"
        f"【NLP 意图分析结果】\n"
        f"主要意图：{main_intent_name}\n"
        f"意图详情：{'、'.join(intent_parts) if intent_parts else '通用'}\n"
        f"关键词：{'、'.join(keywords[:8]) if keywords else '无'}\n\n"
        f"请基于以上分析给出针对性回答，语气热情友好。"
    )
    return prompt


async def ai_chat_with_nlp(query: str) -> Dict[str, Any]:
    """
    集成了 NLP 分析的 AI 问答

    流程：
    1. 用 NLP 模块 analyze_query 分析用户问题
    2. 如果命中旅游意图词库（intents 非空）→ 构建增强提示词给 AI
    3. 如果未命中 → 直接将原问题丢给 AI
    """
    # Step 1: NLP 分析
    try:
        nlp_result = nlp_analyze_query(query)
        logger.info(f"NLP 分析: intents={nlp_result.get('intents')}, keywords={nlp_result.get('keywords')}")
    except Exception as e:
        logger.warning(f"NLP 分析失败: {e}")
        nlp_result = {}

    # Step 2: 判断是否旅游相关
    is_tourism = _is_tourism_related(nlp_result)

    # Step 3: 构建 prompt
    if is_tourism:
        logger.info("旅游相关问题 → 使用增强提示词")
        prompt = _build_tourism_prompt(query, nlp_result)
    else:
        logger.info("非旅游问题 → 直接传递")
        prompt = query

    # Step 4: 调用 AI
    try:
        return await chat_with_deepseek(prompt)
    except Exception as e:
        return {"reply": f"AI 服务异常: {str(e)}", "spots": []}