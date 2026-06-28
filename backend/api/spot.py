from fastapi import APIRouter

try:
    from services.spot_service import get_spot, hot_spots
    from utils.response_utils import error_response, success_response
except ImportError:  # pragma: no cover
    from backend.services.spot_service import get_spot, hot_spots
    from backend.utils.response_utils import error_response, success_response


router = APIRouter(tags=["Spot"])


@router.get("/spots")
def list_hot_spots():
    return success_response(hot_spots(), "success")


@router.get("/spot/{spot_id}")
def spot_detail(spot_id: int):
    spot = get_spot(spot_id)
    if not spot:
        return error_response("景点不存在", code=404)
    return success_response(spot, "success")
