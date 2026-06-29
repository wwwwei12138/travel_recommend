import requests, json, base64, struct, zlib

DEEPSEEK_API_KEY = "sk-3bbd620c986148a9a39fcb38291f9e6e"

# 创建测试图片
def create_png(text="故宫"):
    width, height = 200, 50
    pixels = []
    for y in range(height):
        for x in range(width):
            if 10 <= y <= 40 and 10 <= x <= 190:
                pixels.extend([0, 0, 0, 255])
            else:
                pixels.extend([255, 255, 255, 255])
    raw_data = b""
    for y in range(height):
        raw_data += bytes([0])
        for x in range(width):
            idx = (y * width + x) * 4
            raw_data += bytes(pixels[idx:idx + 4])
    def chunk(chunk_type, data):
        c = chunk_type + data
        return (struct.pack(">I", len(data)) + c +
                struct.pack(">I", zlib.crc32(c) & 0xffffffff))
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    compressed = zlib.compress(raw_data)
    return (b"\x89PNG\r\n\x1a\n" +
            chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", compressed) +
            chunk(b"IEND", b""))

png_data = create_png()
img_b64 = base64.b64encode(png_data).decode()

# 方法1: 直接用文本描述，把base64放文本里
print("=== Method 1: base64 in text ===")
resp = requests.post(
    "https://api.deepseek.com/v1/chat/completions",
    headers={"Authorization": f"Bearer {DEEPSEEK_API_KEY}", "Content-Type": "application/json"},
    json={
        "model": "deepseek-v4-flash",
        "messages": [{"role": "user", "content": f"这是一张base64编码的PNG图片，请描述图片内容：{img_b64[:50]}..."}],
        "max_tokens": 100
    },
    timeout=30
)
print(f"  Status: {resp.status_code}")
if resp.status_code == 200:
    r = resp.json()
    print(f"  Reply: {r['choices'][0]['message']['content'][:100]}")
else:
    print(f"  Error: {resp.text[:200]}")

# 方法2: 查看DeepSeek所有可用模型和endpoint
print("\n=== Method 2: Check available endpoints ===")
resp2 = requests.get(
    "https://api.deepseek.com/models",
    headers={"Authorization": f"Bearer {DEEPSEEK_API_KEY}"},
    timeout=10
)
print(f"  Models: {resp2.text[:500]}")

# 方法3: 试试直接用百度地标识别API（这个有权限）
print("\n=== Method 3: 百度地标识别 ===")
BAIDU_API_KEY = "8NtoiWdgTnS157Q2Lk5FkILc"
BAIDU_SECRET_KEY = "wF44jMQUAM9wOY8AYjSiIdO4lVWMxbpu"

# 先拿token
token_resp = requests.post(
    "https://aip.baidubce.com/oauth/2.0/token",
    params={"grant_type": "client_credentials", "client_id": BAIDU_API_KEY, "client_secret": BAIDU_SECRET_KEY},
    timeout=10
)
token_data = token_resp.json()
print(f"  Token: {'OK' if 'access_token' in token_data else 'FAIL'}")

# 试用百度通用物体识别
if "access_token" in token_data:
    token = token_data["access_token"]
    for api_name, url in [
        ("通用物体识别", "https://aip.baidubce.com/rest/2.0/image-classify/v2/advanced_general"),
        ("地标识别", "https://aip.baidubce.com/rest/2.0/image-classify/v1/landmark"),
    ]:
        resp3 = requests.post(
            url,
            params={"access_token": token},
            data={"image": img_b64},
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            timeout=15
        )
        r3 = resp3.json()
        has_permission = "error_code" not in r3 or r3.get("error_code") != 6
        print(f"  {api_name}: {'✅ 有权限' if has_permission else '❌ 无权限'}")
        if has_permission:
            print(f"    Result: {json.dumps(r3, ensure_ascii=False)[:200]}")