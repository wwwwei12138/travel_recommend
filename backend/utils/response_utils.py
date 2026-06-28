from typing import Any, Dict, Optional


def success_response(data: Any = None, message: str = "success") -> Dict[str, Any]:
    return {
        "code": 200,
        "success": True,
        "message": message,
        "data": data,
    }


def error_response(
    message: str,
    code: int = 400,
    data: Optional[Any] = None,
) -> Dict[str, Any]:
    return {
        "code": code,
        "success": False,
        "message": message,
        "data": data,
    }
