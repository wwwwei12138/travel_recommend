import requests

# 替换成你的真实 Key
API_KEY = "7uCHD8MQ23a0vByaxoZzFfwy"
SECRET_KEY = "TT7SkAbzXevXfi3prmqgcmLWxNKlz3B8"

url = "https://aip.baidubce.com/oauth/2.0/token"
params = {
    "grant_type": "client_credentials",
    "client_id": API_KEY,
    "client_secret": SECRET_KEY
}

print("请求参数:", params)
print("请求URL:", url)

try:
    response = requests.post(url, params=params, timeout=10)
    print("状态码:", response.status_code)
    print("响应:", response.text)
    if response.status_code == 200:
        print("✅ Token获取成功!")
        data = response.json()
        print("Access Token:", data.get("access_token", "无")[:50] + "...")
    else:
        print("❌ 认证失败，请检查 API Key 和 Secret Key")
except Exception as e:
    print("错误:", e)