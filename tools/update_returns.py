"""매일 카디프생명 공시실(특별계정현황)에서 시그니처 ETF변액 2.0 수익률을 읽어
index.html 안의 펀드 수익률과 공시 기준일을 바꿉니다. 바뀐 게 없으면 파일을 건드리지 않습니다."""
import http.cookiejar
import json
import re
import sys
import urllib.request

PAGE = 'https://www.cardif.co.kr/disclosure/papav101.do'
API = 'https://www.cardif.co.kr/pa/pav/rest/selectSpecialAccountList.do'
PRODUCT = '5912'  # 시그니처 ETF변액연금보험 2.0(적립형). 저축 2.0(5502)과 펀드·수익률 동일
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
FILE = 'index.html'


def fetch():
    jar = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    op.addheaders = [('User-Agent', UA)]
    op.open(PAGE, timeout=60).read()
    req = urllib.request.Request(API, data=json.dumps({'listType': 'search', 'productcode': PRODUCT}).encode(),
                                 headers={'Content-Type': 'application/json', 'X-Requested-With': 'XMLHttpRequest',
                                          'Referer': PAGE})
    d = json.loads(op.open(req, timeout=60).read().decode('utf-8'))
    return d['data']['search_productFileList']


def num(v):
    v = (v or '').strip()
    if v in ('', '-'):
        return None
    return round(float(v), 2)


def main():
    rows = fetch()
    if len(rows) < 30:
        sys.exit('펀드 수가 너무 적음: %d' % len(rows))
    dates = {r['recorddate'] for r in rows}
    if len(dates) != 1 or not re.fullmatch(r'\d{4}\.\d{2}\.\d{2}', next(iter(dates))):
        sys.exit('기준일 이상: %s' % dates)
    new_date = dates.pop()

    s = open(FILE, encoding='utf-8').read()
    m = re.search(r'(window\.TZ_FUNDS = )(.*?)(;</script>)', s, re.S)
    funds = json.loads(m.group(2))
    old = re.search(r'공시 기준일 (\d{4}\.\d{2}\.\d{2})', s).group(1)
    if new_date < old:
        sys.exit('공시 기준일이 더 과거임: %s < %s' % (new_date, old))

    by = {f['fund']: f for f in funds}
    hit = 0
    for r in rows:
        f = by.get(r['fundname'])
        if not f:
            print('새 펀드(건너뜀):', r['fundname'])
            continue
        t = r['tot'].split('##')
        if len(t) != 7:
            sys.exit('수익률 형식 이상: %s' % r['tot'])
        for k, v in zip(['m1', 'm3', 'm6', 'y1', 'y3', 'y5', 'ytd'], t):
            f[k] = num(v)
        f['cum'] = num(r['yrs'])
        hit += 1
    if hit < len(funds) - 3:
        sys.exit('맞는 펀드가 너무 적음: %d/%d' % (hit, len(funds)))

    data = json.dumps(funds, ensure_ascii=False).replace('<', '\\u003c')
    out = s[:m.start(2)] + data + s[m.end(2):]
    out = out.replace('기준일 ' + old, '기준일 ' + new_date)
    if out == s:
        print('변경 없음 (기준일 %s)' % new_date)
        return
    open(FILE, 'w', encoding='utf-8').write(out)
    print('업데이트: %s → %s, 펀드 %d개' % (old, new_date, hit))


if __name__ == '__main__':
    main()
