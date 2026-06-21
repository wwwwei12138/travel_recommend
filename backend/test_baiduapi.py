"""测试百度地标识别API"""


import os
from dotenv import load_dotenv
from aip import AipImageClassify

# 加载环境变量
load_dotenv()

# 获取配置
APP_ID = os.getenv('BAIDU_APP_ID', '')
API_KEY = os.getenv('BAIDU_API_KEY')
SECRET_KEY = os.getenv('BAIDU_SECRET_KEY')

# 检查配置
if not API_KEY or not SECRET_KEY:
    print("❌ 错误：未找到百度API配置，请检查 .env 文件")
    print("需要配置：BAIDU_API_KEY 和 BAIDU_SECRET_KEY")
    exit(1)

print(f"✅ API_KEY: {API_KEY[:10]}...")
print(f"✅ SECRET_KEY: {SECRET_KEY[:10]}...")

# 初始化客户端
client = AipImageClassify(APP_ID, API_KEY, SECRET_KEY)

# 读取图片
image_path = "test_baiduapi.jpg"

if not os.path.exists(image_path):
    print(f"❌ 错误：图片不存在 - {image_path}")
    print("请放一张图片到当前目录，命名为 test.jpg")
    exit(1)

print(f"✅ 找到图片: {image_path}")

with open(image_path, 'rb') as f:
    image = f.read()

print("🔄 正在调用百度地标识别API...")

# 调用地标识别
try:
    result = client.landmark(image)
    print("\n📡 API返回结果：")
    print(result)
    
    # 解析结果
    if 'result' in result and result['result']:
        landmark = result['result'].get('landmark', '未知')
        score = result['result'].get('score', 0)
        print(f"\n✅ 识别结果：{landmark}")
        print(f"📊 置信度：{score}")
        
        # 如果有位置信息
        if 'location' in result['result']:
            loc = result['result']['location']
            print(f"📍 位置：左{loc.get('left')} 顶{loc.get('top')}")
    else:
        print("\n⚠️ 未识别到地标")
        if 'error_msg' in result:
            print(f"错误信息：{result['error_msg']}")
            
except Exception as e:
    print(f"❌ 调用失败：{e}")