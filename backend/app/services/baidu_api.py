import requests
import base64
import time
from app.config import config

_access_token = None
_token_expires_at = 0


def get_access_token():
    """获取百度API的Access Token（同步版本）"""
    global _access_token, _token_expires_at
    
    if _access_token and time.time() < _token_expires_at - 300:
        return _access_token
    
    url = config.BAIDU_TOKEN_URL
    params = {
        "grant_type": "client_credentials",
        "client_id": config.BAIDU_API_KEY,
        "client_secret": config.BAIDU_SECRET_KEY
    }
    
    try:
        response = requests.post(url, params=params, timeout=10)
        data = response.json()
        
        if "access_token" in data:
            _access_token = data["access_token"]
            _token_expires_at = time.time() + data.get("expires_in", 2592000)
            print(f"✅ 百度Token获取成功")
            return _access_token
        else:
            print(f"❌ 百度Token获取失败: {data}")
            return None
    except Exception as e:
        print(f"❌ 百度Token请求异常: {e}")
        return None


def recognize_landmark(image_bytes: bytes):
    """
    调用百度地标识别API（同步版本）
    参数: image_bytes - 图片二进制数据
    返回: {"name": 景点名称, "score": 置信度} 或 None
    """
    try:
        # 1. 获取 Access Token
        access_token = get_access_token()
        if not access_token:
            return None
        
        # 2. 将图片转为 Base64
        image_base64 = base64.b64encode(image_bytes).decode('utf-8')
        
        # 3. 调用地标识别API
        url = f"{config.BAIDU_LANDMARK_URL}?access_token={access_token}"
        
        print(f"🌐 调用百度地标识别API...")
        
        response = requests.post(
            url,
            data={"image": image_base64},
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            timeout=15
        )
        result = response.json()
        print(f"📦 百度API返回: {result}")
        
        # 4. 解析结果
        landmark_name = None
        confidence = 0.5
        
        if "result" in result:
            res = result["result"]
            if isinstance(res, dict) and "landmark" in res:
                landmark_name = res["landmark"]
                confidence = 0.8
            elif isinstance(res, list) and len(res) > 0:
                landmark_name = res[0].get("name")
                confidence = res[0].get("score", 0.8)
        
        if landmark_name:
            print(f"✅ 识别成功: {landmark_name}")
            return {
                "name": landmark_name,
                "score": confidence
            }
        else:
            print(f"⚠️ 未识别到地标")
            return None
            
    except Exception as e:
        print(f"❌ 百度API调用失败: {e}")
        import traceback
        traceback.print_exc()
        return None


# 景点名称映射
LANDMARK_ALIAS_MAP = {
    "故宫博物院": "故宫",
    "紫禁城": "故宫",
    "颐和园": "颐和园",
    "八达岭长城": "长城",
    "居庸关长城": "长城",
    "慕田峪长城": "长城",
    "西湖风景名胜区": "西湖",
    "杭州西湖": "西湖",
    "庐山风景名胜区": "庐山",
    "东方明珠广播电视塔": "东方明珠",
    "东方明珠塔": "东方明珠",
    "外滩": "外滩",
    "上海外滩": "外滩",
    "鼓浪屿": "鼓浪屿",
    "厦门鼓浪屿": "鼓浪屿",
    "兵马俑": "兵马俑",
    "秦始皇兵马俑": "兵马俑",
    "奥林匹克公园": "鸟巢",
    "水立方": "水立方",
}


def map_landmark_name(baidu_name: str) -> str:
    if baidu_name in LANDMARK_ALIAS_MAP:
        return LANDMARK_ALIAS_MAP[baidu_name]
    return baidu_name