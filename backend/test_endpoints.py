import urllib.request
import json
import uuid

def test(url, method='GET', data=None, headers=None):
    if headers is None:
        headers = {}
    try:
        if method == 'GET':
            req = urllib.request.Request(url, headers=headers)
        else:
            req = urllib.request.Request(url, data=data, headers=headers)
        r = urllib.request.urlopen(req, timeout=10)
        body = r.read().decode()
        d = json.loads(body)
        print(f'✅ {method} {url}')
        print(f'   Status: {r.status}, Code: {d.get("code")}')
        return d
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        print(f'❌ {method} {url}')
        print(f'   HTTP {e.code}: {body[:200]}')
        return None
    except Exception as e:
        print(f'💥 {method} {url}')
        print(f'   Error: {e}')
        return None

BASE = 'http://127.0.0.1:8000'

print('='*60)
print('1. GET /api/v1/spots - 热门景点列表')
print('='*60)
d = test(f'{BASE}/api/v1/spots')
if d and isinstance(d.get('data'), list):
    print(f'   Found {len(d["data"])} spots')
    for spot in d['data'][:3]:
        print(f'   - {spot["id"]}: {spot["name"]} ({spot["city"]})')

print()
print('='*60)
print('2. POST /api/v1/recommend/by-image - 图片识别')
print('='*60)
# Build multipart form data manually
boundary = '----' + uuid.uuid4().hex
body_parts = []
body_parts.append(f'--{boundary}\r\n')
body_parts.append('Content-Disposition: form-data; name="image"; filename="test.jpg"\r\n')
body_parts.append('Content-Type: image/jpeg\r\n')
body_parts.append('\r\n')
body_parts.append('fake-image-content-for-testing')
body_parts.append(f'\r\n--{boundary}--\r\n')
body_bytes = ''.join(body_parts).encode()

d = test(
    f'{BASE}/api/v1/recommend/by-image',
    method='POST',
    data=body_bytes,
    headers={'Content-Type': f'multipart/form-data; boundary={boundary}'}
)

print()
print('='*60)
print('3. POST /api/v1/recommend/by-text - 文本推荐')
print('='*60)
# Send as JSON
d = test(
    f'{BASE}/api/v1/recommend/by-text',
    method='POST',
    data=json.dumps({"query": "想去海边度假"}).encode(),
    headers={'Content-Type': 'application/json'}
)

print()
print('='*60)
print('4. GET /api/v1/spot/1 - 景点详情')
print('='*60)
d = test(f'{BASE}/api/v1/spot/1')