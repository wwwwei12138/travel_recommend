import requests
import base64
import time
from app.config import config

_landmark_token = None
_landmark_token_expires = 0


def get_landmark_token():
    """获取百度地标识别API的Access Token"""
    global _landmark_token, _landmark_token_expires
    
    if _landmark_token and time.time() < _landmark_token_expires - 300:
        return _landmark_token
    
    url = config.BAIDU_TOKEN_URL
    params = {
        "grant_type": "client_credentials",
        "client_id": config.BAIDU_LANDMARK_API_KEY,
        "client_secret": config.BAIDU_LANDMARK_SECRET_KEY
    }
    
    try:
        response = requests.post(url, params=params, timeout=10)
        data = response.json()
        
        if "access_token" in data:
            _landmark_token = data["access_token"]
            _landmark_token_expires = time.time() + data.get("expires_in", 2592000)
            print(f"✅ 百度地标Token获取成功")
            return _landmark_token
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
        access_token = get_landmark_token()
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
    "秦始皇陵": "兵马俑",
    "奥林匹克公园": "鸟巢",
    "水立方": "水立方",
    "嘉峪关": "嘉峪关",
    "嘉峪关长城": "嘉峪关",
    "张家界": "张家界",
    "张家界国家森林公园": "张家界",
    "九寨沟": "九寨沟",
    "九寨沟风景名胜区": "九寨沟",
    "泰山": "泰山",
    "泰山风景名胜区": "泰山",
    "黄山": "黄山",
    "黄山风景名胜区": "黄山",
    "黄鹤楼": "黄鹤楼",
    "武汉黄鹤楼": "黄鹤楼",
    "岳阳楼": "岳阳楼",
    "天坛": "天坛",
    "北京天坛": "天坛",
    "丽江古城": "丽江古城",
    "大理古城": "洱海",
    "洱海": "洱海",
    "都江堰": "都江堰",
    "青城山": "青城山",
    "大熊猫基地": "大熊猫基地",
    "成都大熊猫繁育研究基地": "大熊猫基地",
    "兵马俑博物馆": "兵马俑",
    "拙政园": "拙政园",
    "苏州拙政园": "拙政园",
    "南京夫子庙": "夫子庙",
    "夫子庙秦淮河": "夫子庙",
    "中山陵": "中山陵",
    "西安古城墙": "古城墙",
    "西安城墙": "古城墙",
    "鼓浪屿日光岩": "鼓浪屿",
}


def map_landmark_name(baidu_name: str) -> str:
    # 1. 去掉括号中的备注再匹配（百度经常返回"鸟巢（国家体育馆）"这种）
    import re
    clean_name = re.sub(r'[（(][^）)]*[）)]', '', baidu_name).strip()
    
    # 2. 精确映射匹配（用原始名和清理名都试一次）
    for name in [baidu_name, clean_name]:
        if name in LANDMARK_ALIAS_MAP:
            return LANDMARK_ALIAS_MAP[name]
    
    # 3. 关键词包含匹配
    all_db_names = set(LANDMARK_ALIAS_MAP.values())  # 所有数据库中的景点名
    for name in [baidu_name, clean_name]:
        # 3a. 检查百度名是否直接等于某个数据库名
        if name in all_db_names:
            return name
        # 3b. 检查百度名是否包含某个数据库名（如"鸟巢（国家体育馆）"包含"鸟巢"）
        for db_name in all_db_names:
            if db_name in name or name in db_name:
                return db_name
        # 3c. 检查映射键是否包含在百度名中
        for key, value in LANDMARK_ALIAS_MAP.items():
            if key in name or name in key:
                return value
    
    return baidu_name
