"""百度AI视觉服务 - 地标/景点识别

使用百度地标识别API，输入图片，输出景点名称和置信度。

方案A：调用百度AI开放平台的「地标识别」接口
- 输入：图片路径 或 图片二进制数据
- 输出：{
    "landmark": "景点名称（如：黄山迎客松）",
    "confidence": 置信度 (0~1),
    "location": 位置信息（可选）
  }
"""

import os
import base64
import logging
from typing import Optional, Dict, Any, Tuple
from dotenv import load_dotenv
from aip import AipImageClassify

# 加载环境变量
load_dotenv()

logger = logging.getLogger(__name__)


class BaiduVisionService:
    """百度AI视觉服务封装"""

    def __init__(self):
        self.app_id = os.getenv('BAIDU_APP_ID', '')
        self.api_key = os.getenv('BAIDU_API_KEY', '')
        self.secret_key = os.getenv('BAIDU_SECRET_KEY', '')

        # 检查配置是否完整
        if not self.api_key or not self.secret_key:
            logger.warning("百度API配置不完整，请检查 .env 文件中的 BAIDU_API_KEY 和 BAIDU_SECRET_KEY")
            self.client = None
        else:
            # 初始化百度AI客户端
            self.client = AipImageClassify(self.app_id, self.api_key, self.secret_key)
            logger.info("✅ 百度AI视觉服务初始化成功")

    def is_ready(self) -> bool:
        """检查服务是否可用"""
        return self.client is not None

    def recognize_landmark_from_path(self, image_path: str) -> Dict[str, Any]:
        """从图片文件路径识别地标

        Args:
            image_path: 图片文件路径

        Returns:
            {
                "success": bool,
                "landmark": str or None,
                "confidence": float or None,
                "location": dict or None,
                "error": str or None
            }
        """
        if not self.client:
            return {
                "success": False,
                "landmark": None,
                "confidence": None,
                "location": None,
                "error": "百度API未配置，请检查环境变量"
            }

        if not os.path.exists(image_path):
            return {
                "success": False,
                "landmark": None,
                "confidence": None,
                "location": None,
                "error": f"图片文件不存在: {image_path}"
            }

        try:
            with open(image_path, 'rb') as f:
                image_data = f.read()
            return self.recognize_landmark(image_data)
        except Exception as e:
            logger.error(f"读取图片失败: {e}")
            return {
                "success": False,
                "landmark": None,
                "confidence": None,
                "location": None,
                "error": f"读取图片失败: {str(e)}"
            }

    def recognize_landmark(self, image_data: bytes) -> Dict[str, Any]:
        """从图片二进制数据识别地标

        Args:
            image_data: 图片二进制数据

        Returns:
            {
                "success": bool,
                "landmark": str or None,    # 景点名称
                "confidence": float or None, # 置信度
                "location": dict or None,    # 位置信息
                "error": str or None
            }
        """
        if not self.client:
            return {
                "success": False,
                "landmark": None,
                "confidence": None,
                "location": None,
                "error": "百度API未配置，请检查环境变量"
            }

        try:
            logger.info("🔄 正在调用百度地标识别API...")
            result = self.client.landmark(image_data)
            logger.debug(f"API返回结果: {result}")

            # 检查API返回是否有错误
            if 'error_code' in result:
                error_msg = result.get('error_msg', '未知错误')
                logger.error(f"百度API错误 [{result['error_code']}]: {error_msg}")
                return {
                    "success": False,
                    "landmark": None,
                    "confidence": None,
                    "location": None,
                    "error": f"百度API错误: {error_msg}"
                }

            # 解析识别结果
            if 'result' in result and result['result']:
                landmark_info = result['result']
                landmark = landmark_info.get('landmark', '')
                score = landmark_info.get('score', 0)

                # 转换为小数置信度（百度返回的score通常是0-100或0-1）
                confidence = score / 100.0 if score > 1 else score

                location = None
                if 'location' in landmark_info:
                    loc = landmark_info['location']
                    location = {
                        "left": loc.get('left'),
                        "top": loc.get('top'),
                        "width": loc.get('width'),
                        "height": loc.get('height')
                    }

                logger.info(f"✅ 识别结果: {landmark} (置信度: {confidence:.2%})")

                return {
                    "success": True,
                    "landmark": landmark,
                    "confidence": round(confidence, 4),
                    "location": location,
                    "error": None
                }
            else:
                logger.warning("⚠️ 未识别到地标")
                return {
                    "success": False,
                    "landmark": None,
                    "confidence": None,
                    "location": None,
                    "error": "未识别到地标"
                }

        except Exception as e:
            logger.error(f"地标识别调用失败: {e}")
            return {
                "success": False,
                "landmark": None,
                "confidence": None,
                "location": None,
                "error": f"地标识别调用失败: {str(e)}"
            }

    def recognize_landmark_from_base64(self, base64_str: str) -> Dict[str, Any]:
        """从Base64编码的图片数据识别地标

        Args:
            base64_str: Base64编码的图片数据

        Returns:
            同 recognize_landmark
        """
        try:
            image_data = base64.b64decode(base64_str)
            return self.recognize_landmark(image_data)
        except Exception as e:
            logger.error(f"Base64解码失败: {e}")
            return {
                "success": False,
                "landmark": None,
                "confidence": None,
                "location": None,
                "error": f"Base64解码失败: {str(e)}"
            }


# 创建全局单例
vision_service = BaiduVisionService()
