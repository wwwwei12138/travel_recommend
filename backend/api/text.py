from typing import Dict, List, Optional

from fastapi import APIRouter
from pydantic import BaseModel, Field

try:
    from services.nlp_engine import analyze_text, recommend_by_query, statistics
except ImportError:
    from backend.services.nlp_engine import analyze_text, recommend_by_query, statistics


router = APIRouter(prefix="/nlp", tags=["NLP"])


class RecommendRequest(BaseModel):
    query: str = Field(..., min_length=1)
    comments: Optional[List[Dict]] = None
    spot_id: Optional[str] = None
    limit: Optional[int] = Field(default=None, ge=1)
    top_n: int = Field(default=10, ge=1, le=50)
    min_rating: Optional[float] = Field(default=None, ge=0, le=5)
    sentiment_filter: Optional[str] = None
    intent_filter: Optional[str] = None
    json_path: Optional[str] = None


class AnalyzeRequest(BaseModel):
    content: str = Field(..., min_length=1)
    rating: Optional[float] = Field(default=None, ge=0, le=5)


class StatisticsRequest(BaseModel):
    comments: Optional[List[Dict]] = None
    spot_id: Optional[str] = None
    limit: Optional[int] = Field(default=None, ge=1)
    json_path: Optional[str] = None


@router.post("/recommend")
def recommend_endpoint(payload: RecommendRequest):
    return recommend_by_query(**payload.model_dump())


@router.post("/analyze")
def analyze_endpoint(payload: AnalyzeRequest):
    return analyze_text(**payload.model_dump())


@router.post("/statistics")
def statistics_endpoint(payload: StatisticsRequest):
    return statistics(**payload.model_dump())
