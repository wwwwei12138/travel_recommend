from fastapi.responses import JSONResponse
from app.schemas.response import ResponseModel

def success(data=None, message="success"):
    return JSONResponse(
        status_code=200,
        content=ResponseModel(code=200, message=message, data=data).dict()
    )

def error(message="error", code=400):
    return JSONResponse(
        status_code=code,
        content=ResponseModel(code=code, message=message, data=None).dict()
    )