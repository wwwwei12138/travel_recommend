import logging
from typing import Any, Dict, List

try:
    from services.deepseek_service import DeepSeekUnavailable, generate_recommendation_answer
    from services.recommender import recommend_by_text
except ImportError:  # pragma: no cover
    from backend.services.deepseek_service import DeepSeekUnavailable, generate_recommendation_answer
    from backend.services.recommender import recommend_by_text


logger = logging.getLogger(__name__)


def _candidate_lines(recommendations: List[Dict[str, Any]]) -> str:
    lines = []
    for index, item in enumerate(recommendations, start=1):
        lines.append(
            "\n".join(
                [
                    f"{index}. {item.get('name', '')}",
                    f"   匹配分：{item.get('score', 0)}",
                    f"   命中关键词：{'、'.join(item.get('matched_keywords') or [])}",
                    f"   推荐理由：{item.get('match_reason', '')}",
                    f"   简介：{item.get('description', '')}",
                ]
            )
        )
    return "\n".join(lines)


def build_recommendation_prompt(nlp_result: Dict[str, Any]) -> str:
    analysis = nlp_result.get("nlp_analysis") or {}
    recommendations = nlp_result.get("recommendations") or []

    return f"""你是旅游景点推荐助手。

用户原始需求：
{nlp_result.get("query", "")}

NLP 模块已经完成需求分析和数据库候选景点匹配，结果如下：

关键词：
{"、".join(analysis.get("keywords") or [])}

意图：
{"、".join(analysis.get("intent") or [])}

情感倾向：
{analysis.get("sentiment", "")}

候选景点：
{_candidate_lines(recommendations)}

回答要求：
1. 只能基于上面候选景点回答，不能编造新的景点。
2. 不能编造门票、开放时间、地址、交通等候选数据中没有的信息。
3. 推荐顺序必须优先参考 NLP 匹配分。
4. 先给出 1 段总推荐结论。
5. 再列出 2 到 3 个最推荐景点及原因。
6. 如果候选景点不足，请明确说明“当前匹配结果有限，仅供参考”。
7. 语气自然，适合直接展示给用户。
8. 输出中文。"""


def _fallback_answer(nlp_result: Dict[str, Any], reason: str = "") -> str:
    recommendations = nlp_result.get("recommendations") or []
    if not recommendations:
        return "暂未找到匹配景点，可尝试更换关键词或放宽筛选条件。"

    names = "、".join(item.get("name", "") for item in recommendations[:3] if item.get("name"))
    suffix = f"（{reason}）" if reason else ""
    return f"已根据您的需求完成景点匹配，AI 总结暂不可用{suffix}。可以优先参考：{names}。"


async def smart_recommend(query: str, top_n: int = 5) -> Dict[str, Any]:
    nlp_result = recommend_by_text(query=query, top_n=top_n)
    recommendations = nlp_result.get("recommendations") or []

    if not recommendations:
        return {
            **nlp_result,
            "ai_answer": _fallback_answer(nlp_result),
            "ai_status": "skipped_no_candidates",
        }

    prompt = build_recommendation_prompt(nlp_result)
    try:
        ai_answer = await generate_recommendation_answer(prompt)
        ai_status = "ok"
    except DeepSeekUnavailable as exc:
        logger.warning("DeepSeek unavailable for smart recommendation: %s", exc)
        ai_answer = _fallback_answer(nlp_result, str(exc))
        ai_status = "fallback"
    except Exception as exc:  # pragma: no cover - defensive guard
        logger.exception("unexpected smart recommendation error")
        ai_answer = _fallback_answer(nlp_result, "AI 总结生成失败")
        ai_status = "fallback"

    return {
        **nlp_result,
        "ai_answer": ai_answer,
        "ai_status": ai_status,
    }
