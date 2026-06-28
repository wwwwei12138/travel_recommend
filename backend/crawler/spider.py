import requests
from bs4 import BeautifulSoup
import time
import random
import pymysql
from datetime import datetime

# 数据库配置（与项目保持一致）
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '888888',
    'database': 'travel_recommend',
    'charset': 'utf8mb4'
}

# 景点数据源配置
# 方案1：使用公开API（推荐，稳定）
TOURISM_API_URLS = [
    "https://www.mddzx.cn/api/scenic/list",  # 旅游景点API（示例）
]

# 方案2：手动整理的热门景点（兜底方案）
FALLBACK_SPOTS = [
    # 北京
    {"name": "故宫", "city": "北京", "tags": "历史建筑,文化,皇家", "heat_score": 1000},
    {"name": "长城", "city": "北京", "tags": "历史建筑,爬山,文化", "heat_score": 950},
    {"name": "颐和园", "city": "北京", "tags": "园林,避暑,皇家", "heat_score": 900},
    {"name": "天坛", "city": "北京", "tags": "历史建筑,文化,宗教", "heat_score": 850},
    {"name": "圆明园", "city": "北京", "tags": "历史建筑,园林,文化", "heat_score": 800},
    {"name": "恭王府", "city": "北京", "tags": "历史建筑,文化,清代", "heat_score": 750},
    {"name": "什刹海", "city": "北京", "tags": "湖泊,休闲,夜景", "heat_score": 700},
    {"name": "鸟巢", "city": "北京", "tags": "现代建筑,体育,打卡", "heat_score": 680},
    {"name": "水立方", "city": "北京", "tags": "现代建筑,体育,打卡", "heat_score": 650},
    {"name": "香山公园", "city": "北京", "tags": "爬山,红叶,自然", "heat_score": 620},
    
    # 上海
    {"name": "外滩", "city": "上海", "tags": "夜景,江景,历史建筑", "heat_score": 950},
    {"name": "东方明珠", "city": "上海", "tags": "现代建筑,观景,地标", "heat_score": 900},
    {"name": "迪士尼乐园", "city": "上海", "tags": "主题公园,亲子,娱乐", "heat_score": 880},
    {"name": "豫园", "city": "上海", "tags": "园林,历史建筑,文化", "heat_score": 800},
    {"name": "南京路步行街", "city": "上海", "tags": "购物,美食,商业街", "heat_score": 780},
    {"name": "上海中心大厦", "city": "上海", "tags": "现代建筑,观景,地标", "heat_score": 750},
    {"name": "田子坊", "city": "上海", "tags": "文艺,小店,打卡", "heat_score": 720},
    {"name": "新天地", "city": "上海", "tags": "时尚,餐饮,休闲", "heat_score": 700},
    
    # 杭州
    {"name": "西湖", "city": "杭州", "tags": "湖泊,园林,文化", "heat_score": 950},
    {"name": "灵隐寺", "city": "杭州", "tags": "寺庙,宗教,历史", "heat_score": 850},
    {"name": "千岛湖", "city": "杭州", "tags": "湖泊,自然,休闲", "heat_score": 820},
    {"name": "宋城", "city": "杭州", "tags": "主题公园,表演,文化", "heat_score": 750},
    {"name": "西溪湿地", "city": "杭州", "tags": "湿地,自然,生态", "heat_score": 720},
    {"name": "雷峰塔", "city": "杭州", "tags": "历史建筑,观景,文化", "heat_score": 700},
    {"name": "断桥", "city": "杭州", "tags": "桥梁,历史,打卡", "heat_score": 680},
    
    # 成都
    {"name": "宽窄巷子", "city": "成都", "tags": "古街,美食,文化", "heat_score": 880},
    {"name": "锦里", "city": "成都", "tags": "古街,美食,民俗", "heat_score": 850},
    {"name": "大熊猫基地", "city": "成都", "tags": "熊猫,亲子,动物", "heat_score": 900},
    {"name": "都江堰", "city": "成都", "tags": "水利工程,历史,文化", "heat_score": 830},
    {"name": "青城山", "city": "成都", "tags": "爬山,道教,自然", "heat_score": 800},
    {"name": "武侯祠", "city": "成都", "tags": "历史建筑,文化,三国", "heat_score": 750},
    {"name": "杜甫草堂", "city": "成都", "tags": "历史建筑,文化,文人", "heat_score": 720},
    {"name": "春熙路", "city": "成都", "tags": "购物,美食,商业街", "heat_score": 780},
    
    # 西安
    {"name": "兵马俑", "city": "西安", "tags": "历史遗迹,考古,文化", "heat_score": 950},
    {"name": "大雁塔", "city": "西安", "tags": "历史建筑,佛教,文化", "heat_score": 850},
    {"name": "钟楼", "city": "西安", "tags": "历史建筑,地标,夜景", "heat_score": 800},
    {"name": "回民街", "city": "西安", "tags": "美食,小吃,民俗", "heat_score": 820},
    {"name": "古城墙", "city": "西安", "tags": "历史建筑,骑行,文化", "heat_score": 780},
    {"name": "华清宫", "city": "西安", "tags": "历史遗迹,温泉,文化", "heat_score": 750},
    {"name": "大唐不夜城", "city": "西安", "tags": "夜景,表演,文化", "heat_score": 880},
    
    # 厦门
    {"name": "鼓浪屿", "city": "厦门", "tags": "海岛,文艺,建筑", "heat_score": 900},
    {"name": "厦门大学", "city": "厦门", "tags": "校园,风景,打卡", "heat_score": 820},
    {"name": "曾厝垵", "city": "厦门", "tags": "文艺,美食,小店", "heat_score": 780},
    {"name": "环岛路", "city": "厦门", "tags": "海岸,骑行,风景", "heat_score": 750},
    {"name": "南普陀寺", "city": "厦门", "tags": "寺庙,宗教,文化", "heat_score": 720},
    {"name": "胡里山炮台", "city": "厦门", "tags": "历史遗迹,军事,文化", "heat_score": 680},
    
    # 其他热门城市
    {"name": "黄山", "city": "黄山", "tags": "爬山,自然,奇石", "heat_score": 880},
    {"name": "张家界", "city": "张家界", "tags": "爬山,自然,奇峰", "heat_score": 900},
    {"name": "九寨沟", "city": "九寨沟", "tags": "湖泊,自然,彩林", "heat_score": 920},
    {"name": "洱海", "city": "大理", "tags": "湖泊,骑行,风景", "heat_score": 850},
    {"name": "丽江古城", "city": "丽江", "tags": "古城,文艺,夜景", "heat_score": 880},
    {"name": "玉龙雪山", "city": "丽江", "tags": "雪山,爬山,自然", "heat_score": 850},
    {"name": "庐山", "city": "九江", "tags": "爬山,避暑,自然", "heat_score": 800},
    {"name": "泰山", "city": "泰安", "tags": "爬山,历史,日出", "heat_score": 820},
    {"name": "青岛栈桥", "city": "青岛", "tags": "海岸,地标,休闲", "heat_score": 780},
    {"name": "八大关", "city": "青岛", "tags": "建筑,园林,拍照", "heat_score": 750},
    {"name": "趵突泉", "city": "济南", "tags": "泉水,园林,自然", "heat_score": 720},
    {"name": "夫子庙", "city": "南京", "tags": "古街,文化,美食", "heat_score": 800},
    {"name": "中山陵", "city": "南京", "tags": "历史遗迹,纪念,文化", "heat_score": 780},
    {"name": "玄武湖", "city": "南京", "tags": "湖泊,休闲,风景", "heat_score": 750},
    {"name": "拙政园", "city": "苏州", "tags": "园林,古典,文化", "heat_score": 850},
    {"name": "周庄", "city": "苏州", "tags": "水乡,古镇,文艺", "heat_score": 800},
    {"name": "虎丘", "city": "苏州", "tags": "历史遗迹,园林,文化", "heat_score": 760},
    {"name": "岳阳楼", "city": "岳阳", "tags": "历史建筑,文化,名楼", "heat_score": 720},
    {"name": "黄鹤楼", "city": "武汉", "tags": "历史建筑,文化,名楼", "heat_score": 780},
    {"name": "东湖", "city": "武汉", "tags": "湖泊,休闲,风景", "heat_score": 720},
    {"name": "橘子洲头", "city": "长沙", "tags": "江景,休闲,文化", "heat_score": 700},
    {"name": "岳麓山", "city": "长沙", "tags": "爬山,文化,书院", "heat_score": 720},
    {"name": "哈尔滨冰雪大世界", "city": "哈尔滨", "tags": "冰雪,主题公园,冬季", "heat_score": 800},
    {"name": "圣索菲亚教堂", "city": "哈尔滨", "tags": "教堂,历史建筑,拍照", "heat_score": 720},
    {"name": "亚龙湾", "city": "三亚", "tags": "海滩,度假,游泳", "heat_score": 850},
    {"name": "天涯海角", "city": "三亚", "tags": "海滩,地标,打卡", "heat_score": 800},
    {"name": "南海观音", "city": "三亚", "tags": "宗教,雕像,文化", "heat_score": 750},
]


def get_spot_description(name, city):
    """根据景点名称生成描述"""
    descriptions = {
        "故宫": "明清两代皇家宫殿，世界文化遗产，中国最大的古代建筑群",
        "长城": "世界七大奇迹之一，中国古代军事防御工程",
        "颐和园": "皇家园林博物馆，汲取江南园林的设计手法",
        "西湖": "人间天堂，十景闻名，被列入世界文化遗产",
        "兵马俑": "世界第八大奇迹，秦始皇陵陪葬坑",
        "鼓浪屿": "海上花园，万国建筑博览馆",
        "黄山": "五岳归来不看山，黄山归来不看岳",
        "九寨沟": "人间仙境，以翠海、叠瀑、彩林闻名",
        "庐山": "避暑胜地，以雄、奇、险、秀闻名",
        "泰山": "五岳之首，历代帝王封禅之地",
    }
    
    # 如果预定义描述存在，使用它
    if name in descriptions:
        return descriptions[name]
    
    # 否则生成通用描述
    tags_info = ""
    if "历史" in str(name) or "文化" in str(name):
        tags_info = "历史悠久的文化名胜"
    elif "自然" in str(name) or "山" in str(name) or "湖" in str(name):
        tags_info = "风景优美的自然景观"
    elif "公园" in str(name) or "乐园" in str(name):
        tags_info = "适合亲子游玩的娱乐场所"
    else:
        tags_info = f"{city}著名旅游景点"
    
    return f"{name}，{tags_info}。吸引众多游客前来观光游览。"


def get_image_url(name):
    """获取景点图片URL（使用unsplash随机图片作为占位）"""
    # 实际项目中可以换成真实的图片URL
    import hashlib
    hash_val = int(hashlib.md5(name.encode()).hexdigest()[:8], 16)
    return f"https://picsum.photos/id/{hash_val % 200 + 100}/400/300"


def save_to_mysql(spots):
    """保存景点数据到MySQL"""
    conn = pymysql.connect(**DB_CONFIG)
    cursor = conn.cursor()
    
    # 先清空现有数据（可选）
    # cursor.execute("TRUNCATE TABLE spots")
    
    inserted_count = 0
    for spot in spots:
        try:
            # 检查是否已存在
            cursor.execute("SELECT id FROM spots WHERE name = %s AND city = %s", (spot['name'], spot['city']))
            if cursor.fetchone():
                print(f"⏭️ 跳过已存在: {spot['name']} - {spot['city']}")
                continue
            
            description = spot.get('description') or get_spot_description(spot['name'], spot['city'])
            image_url = spot.get('image_url') or get_image_url(spot['name'])
            buy_url = spot.get('buy_url') or f"https://example.com/ticket/{spot['name']}"
            
            cursor.execute("""
                INSERT INTO spots (name, city, description, image_url, tags, buy_url, heat_score)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (
                spot['name'],
                spot['city'],
                description,
                image_url,
                spot.get('tags', '景点'),
                buy_url,
                spot.get('heat_score', 500)
            ))
            inserted_count += 1
            print(f"✅ 已插入: {spot['name']} - {spot['city']}")
            
        except Exception as e:
            print(f"❌ 插入失败 {spot['name']}: {e}")
    
    conn.commit()
    cursor.close()
    conn.close()
    
    print(f"\n📊 统计: 成功插入 {inserted_count} 条新数据")
    return inserted_count


def crawl_from_fallback():
    """使用本地数据源"""
    print("📋 使用本地景点数据源...")
    return FALLBACK_SPOTS


def crawl_from_api():
    """尝试从API爬取（示例）"""
    spots = []
    
    for url in TOURISM_API_URLS:
        try:
            print(f"🌐 尝试爬取: {url}")
            response = requests.get(url, timeout=10)
            if response.status_code == 200:
                data = response.json()
                # 根据实际API返回格式解析
                # 这里需要根据实际API调整
                print(f"📦 API返回数据: {data.keys() if isinstance(data, dict) else 'list'}")
            else:
                print(f"⚠️ API返回状态码: {response.status_code}")
        except Exception as e:
            print(f"❌ API爬取失败: {e}")
    
    return spots


def update_heat_score():
    """更新热度分数（模拟）"""
    conn = pymysql.connect(**DB_CONFIG)
    cursor = conn.cursor()
    
    # 随机生成热度分数，让推荐结果更丰富
    cursor.execute("SELECT id, name FROM spots")
    spots_data = cursor.fetchall()
    for spot in spots_data:
         spot_id = spot[0]  # 使用索引而不是键名
         new_score = random.randint(300, 1200)
         cursor.execute("UPDATE spots SET heat_score = %s WHERE id = %s", (new_score, spot_id))
    
    import random
    for spot in spots:
        new_score = random.randint(300, 1200)
        cursor.execute("UPDATE spots SET heat_score = %s WHERE id = %s", (new_score, spot['id']))
    
    conn.commit()
    cursor.close()
    conn.close()
    print(f"✅ 已更新 {len(spots)} 个景点的热度分数")


def main():
    """主函数"""
    print("=" * 50)
    print("🚀 景点数据爬虫开始运行")
    print("=" * 50)
    
    # 1. 获取景点数据
    spots = crawl_from_fallback()
    print(f"📊 共获取 {len(spots)} 个景点")
    
    # 2. 保存到数据库
    inserted = save_to_mysql(spots)
    
    # 3. 更新热度分数（可选）
    if inserted > 0:
        update_heat_score()
    
    # 4. 显示统计
    conn = pymysql.connect(**DB_CONFIG)
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) as total FROM spots")
    total = cursor.fetchone()[0]
    cursor.close()
    conn.close()
    
    print("\n" + "=" * 50)
    print(f"🎉 爬取完成！数据库中共有 {total} 个景点")
    print("=" * 50)


if __name__ == "__main__":
    main()