import urllib.request, json

BASE = 'http://127.0.0.1:8000/api/v1'
queries = ['想去海边度假', '想去看历史文化古迹', '想带孩子去玩', '想去爬山', '想去成都吃美食']

for q in queries:
    req = urllib.request.Request(
        f'{BASE}/recommend/by-text',
        data=json.dumps({'query': q}).encode(),
        headers={'Content-Type': 'application/json'}
    )
    try:
        r = urllib.request.urlopen(req, timeout=10)
        d = json.loads(r.read())
        kw = d.get('data', {}).get('extracted_keywords', [])
        intents = d.get('data', {}).get('query_analysis', {}).get('main_intent', '')
        results = d.get('data', {}).get('results') or d.get('data', {}).get('recommendations') or []
        print(f'【{q}】')
        print(f'   关键词: {kw} | 意图: {intents}')
        for s in results[:3]:
            reason = s.get('match_reason', '')
            print(f'   → {s["name"]}: {reason[:35]}')
        print()
    except urllib.error.HTTPError as e:
        print(f'ERROR {e.code}: {e.read().decode()[:100]}')
    except Exception as e:
        print(f'ERROR: {e}')