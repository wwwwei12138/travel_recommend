import requests, json, base64, struct, zlib

DEEPSEEK_API_KEY = "sk-3bbd620c986148a9a39fcb38291f9e6e"

def create_png():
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

# 1. Test direct API call
print("=== Test 1: Direct API call ===")
png_data = create_png()
img_b64 = base64.b64encode(png_data).decode()
messages = [
    {"role": "system", "content": "你是助手"},
    {"role": "user", "content": [
        {"type": "text", "text": "图片里有什么"},
        {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{img_b64}"}}
    ]}
]

try:
    resp = requests.post(
        "https://api.deepseek.com/v1/chat/completions",
        headers={"Authorization": f"Bearer {DEEPSEEK_API_KEY}", "Content-Type": "application/json"},
        json={"model": "deepseek-v4-flash", "messages": messages, "max_tokens": 500},
        timeout=60
    )
    print(f"Status: {resp.status_code}")
    if resp.status_code == 200:
        r = resp.json()
        reply = r["choices"][0]["message"]["content"]
        print(f"Reply: {reply[:200]}")
    else:
        print(f"Error: {resp.text[:500]}")
except Exception as e:
    print(f"Exception: {e}")

# 2. Test via our OCR endpoint
print("\n=== Test 2: Via our OCR endpoint ===")
resp2 = requests.post(
    "http://127.0.0.1:8000/api/v1/ocr",
    files={"image": ("test.png", png_data, "image/png")},
    timeout=60
)
try:
    r2 = resp2.json()
    print(f"Code: {r2.get('code')}")
    print(f"Reply: {r2.get('data', {}).get('reply', 'no reply')[:200]}")
except:
    print(f"Raw: {resp2.text[:500]}")