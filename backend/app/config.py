import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # 百度OCR（通用文字识别）
    BAIDU_OCR_API_KEY = os.getenv("BAIDU_OCR_API_KEY")
    BAIDU_OCR_SECRET_KEY = os.getenv("BAIDU_OCR_SECRET_KEY")
    
    # 百度地标识别（拍照识景）
    BAIDU_LANDMARK_API_KEY = os.getenv("BAIDU_LANDMARK_API_KEY")
    BAIDU_LANDMARK_SECRET_KEY = os.getenv("BAIDU_LANDMARK_SECRET_KEY")
    
    BAIDU_TOKEN_URL = "https://aip.baidubce.com/oauth/2.0/token"
    BAIDU_LANDMARK_URL = "https://aip.baidubce.com/rest/2.0/image-classify/v1/landmark"
    
    # MySQL
    MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
    MYSQL_PORT = int(os.getenv("MYSQL_PORT", 3306))
    MYSQL_USER = os.getenv("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
    MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "travel_recommend")
    
    # Redis
    REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
    REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))
    REDIS_DB = int(os.getenv("REDIS_DB", 0))
    
    # 服务
    APP_HOST = os.getenv("APP_HOST", "0.0.0.0")
    APP_PORT = int(os.getenv("APP_PORT", 8000))
    
    # DeepSeek
    DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")

config = Config()