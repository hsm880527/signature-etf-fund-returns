import json
d = json.load(open('b.json'))['data']
for k, v in d.items():
    print('KEY', k, type(v).__name__, len(v) if hasattr(v, '__len__') else v)
    if isinstance(v, list):
        for x in v[:2]:
            print(json.dumps(x, ensure_ascii=False))
    else:
        print(json.dumps(v, ensure_ascii=False)[:800])
