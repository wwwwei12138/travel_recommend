from typing import Optional

from fastapi import APIRouter
from pydantic import BaseModel, Field

try:
    from services.recommend_orchestrator import smart_recommend
    from services.recommender import recommend_by_text
    from utils.response_utils import error_response, success_response
except ImportError:  # pragma: no cover
    from backend.services.recommend_orchestrator import smart_recommend
    from backend.services.recommender import recommend_by_text
    from backend.utils.response_utils import error_response, success_response


router = APIRouter(prefix="/recommend", tags=["Recommend"])


class TextQuery(BaseModel):
    query: str = Field(default="")
    top_n: Optional[int] = Field(default=5, ge=1, le=50)


@router.post("/by-text")
def recommend_by_text_api(body: TextQuery):
    query = (body.query or "").strip()
    if not query:
        return error_response("查询内容不能为空", code=400)

    data = recommend_by_text(query=query, top_n=body.top_n or 5)
    return success_response(data, data.get("message", "success"))


@router.post("/smart")
async def smart_recommend_api(body: TextQuery):
    query = (body.query or "").strip()
    if not query:
        return error_response("查询内容不能为空", code=400)

    data = await smart_recommend(query=query, top_n=body.top_n or 5)
    return success_response(data, data.get("message", "success"))
