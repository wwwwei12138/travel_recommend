"""图像识别API接口

提供风景照识别景点/地标的功能。
方案A（调用百度AI API）：封装百度地标识别接口，返回景点名称+置信度。
"""

import logging
from fastapi import APIRouter, UploadFile, File, HTTPException, Form
from fastapi.responses import JSONResponse
from typing import Optional
from services.baidu_vision import vision_service

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/recognize/landmark")
async def recognize_landmark(
    file: UploadFile = File(..., description="风景照片（支持 jpg/png/jpeg/bmp）"),
):
    """📸 识别风景照中的地标/景点

    上传一张风景照片，返回识别的景点名称和置信度。

    - **参数**: 图片文件 (multipart/form-data)
    - **返回**: 景点名称 + 置信度

    ### 返回示例
    ```json
    {
        "success": true,
        "data": {
            "landmark": "黄山迎客松",
            "confidence": 0.95,
            "location": null
        }
    }
    ```
    """
    # 检查服务是否可用
    if not vision_service.is_ready():
        raise HTTPException(
            status_code=503,
            detail={
                "success": False,
                "error": "百度API服务未配置，请联系管理员配置 BAIDU_API_KEY 和 BAIDU_SECRET_KEY"
            }
        )

    # 检查文件类型
    allowed_types = {"image/jpeg", "image/png", "image/jpg", "image/bmp"}
    if file.content_type and file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail={
                "success": False,
                "error": f"不支持的图片类型: {file.content_type}，仅支持 jpg/png/jpeg/bmp"
            }
        )

    try:
        # 读取上传的图片数据
        image_data = await file.read()

        if not image_data:
            raise HTTPException(
                status_code=400,
                detail={
                    "success": False,
                    "error": "上传的图片为空"
                }
            )

        # 检查文件大小（限制10MB）
        max_size = 10 * 1024 * 1024  # 10MB
        if len(image_data) > max_size:
            raise HTTPException(
                status_code=400,
                detail={
                    "success": False,
                    "error": f"图片文件过大（{len(image_data)//1024}KB），最大支持10MB"
                }
            )

        logger.info(f"收到图片识别请求: {file.filename} ({len(image_data)} bytes)")

        # 调用百度地标识别
        result = vision_service.recognize_landmark(image_data)

        if result["success"]:
            return JSONResponse(content={
                "success": True,
                "data": {
                    "landmark": result["landmark"],
                    "confidence": result["confidence"],
                    "location": result["location"]
                }
            })
        else:
            return JSONResponse(content={
                "success": False,
                "error": result["error"]
            })

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"识别请求处理失败: {e}")
        raise HTTPException(
            status_code=500,
            detail={
                "success": False,
                "error": f"服务器内部错误: {str(e)}"
            }
        )


@router.post("/recognize/landmark/base64")
async def recognize_landmark_base64(
    image_base64: str = Form(..., description="Base64编码的图片数据"),
):
    """📸 通过Base64识别风景照中的地标

    上传Base64编码的图片数据，返回识别的景点名称和置信度。
    """
    if not vision_service.is_ready():
        raise HTTPException(
            status_code=503,
            detail={
                "success": False,
                "error": "百度API服务未配置"
            }
        )

    try:
        result = vision_service.recognize_landmark_from_base64(image_base64)

        if result["success"]:
            return JSONResponse(content={
                "success": True,
                "data": {
                    "landmark": result["landmark"],
                    "confidence": result["confidence"],
                    "location": result["location"]
                }
            })
        else:
            return JSONResponse(content={
                "success": False,
                "error": result["error"]
            })

    except Exception as e:
        logger.error(f"Base64识别请求处理失败: {e}")
        raise HTTPException(
            status_code=500,
            detail={
                "success": False,
                "error": f"服务器内部错误: {str(e)}"
            }
        )


@router.get("/recognize/status")
async def recognize_status():
    """检查图像识别服务的状态"""
    return JSONResponse(content={
        "success": True,
        "data": {
            "service": "baidu_vision",
            "available": vision_service.is_ready(),
            "method": "百度AI地标识别API（方案A）"
        }
    })

