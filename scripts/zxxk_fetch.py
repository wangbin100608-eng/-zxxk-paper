#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""zxxk_fetch.py <page_url> [out_dir]
抓取学科网资料页：过两层 JS 挑战 → 取 documentId → 调预览/文字/HTML预览/文档信息接口 → 下载预览图。
依赖：同目录 fetchlib.py、signer.py、solve.js、waf_run.js（node + openssl）。
"""
import sys, os, re, json, subprocess, time, hashlib, urllib.request, urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fetchlib, signer

# 礼貌限速：串行请求，每个请求之间等 DELAY 秒；不要并发、不要轮换代理
DELAY = 1.5
try:
    DELAY = float(os.environ.get('ZXXK_DELAY', DELAY))
except ValueError:
    pass

def pause():
    time.sleep(DELAY)

def fetch_page(url, retries=6):
    """拿页面：被滑块拦住不要停，退避重试、清 cookie 重走挑战，直到拿到。"""
    for attempt in range(retries):
        page = fetchlib.get(url)
        if page:
            return page
        wait = min(60, 10 * (attempt + 1))
        print(f'被验证码拦住，{wait}s 后重试（{attempt+1}/{retries}）', flush=True)
        time.sleep(wait)
        try:
            fetchlib.cj.clear()
        except Exception:
            pass
    return None

def api(si, path, params, referer):
    parts = sorted(f'{k}|{v}' for k, v in params.items())
    data_str = '||'.join(parts)
    sign, _, _ = signer.make_sign(si, data_str)
    q = '&'.join(f'{k}={v}' for k, v in params.items())
    url = 'https://m.zxxk.com' + path + ('?' + q if q else '')
    req = urllib.request.Request(url)
    req.add_header('Referer', referer)
    req.add_header('Accept', 'application/json, text/plain, */*')
    req.add_header('X-Requested-With', 'XMLHttpRequest')
    req.add_header('xkw-sign', sign)
    try:
        r = fetchlib.op.open(req, timeout=30)
        return r.status, r.read().decode('utf-8', 'replace')
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode('utf-8', 'replace')

def main():
    if len(sys.argv) < 2:
        print(__doc__); return
    url = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else 'zxxk_out'
    os.makedirs(out, exist_ok=True)
    m = re.search(r'/soft/(\d+)\.html', url)
    if not m:
        print('URL 里没有 /soft/<id>.html'); return
    doc = m.group(1)

    page = fetch_page(url)
    pause()
    if not page:
        print('多次重试仍被验证码拦住，先保存已有结果，稍后再跑'); return
    open(os.path.join(out, 'page.html'), 'w', encoding='utf-8').write(page)
    print('page', len(page))

    # signInfo（必须最先拿，其它接口都要签名）
    req = urllib.request.Request('https://m.zxxk.com/api/v1/sign/new-app')
    req.add_header('Referer', url); req.add_header('Accept', 'application/json, text/plain, */*'); req.add_header('X-Requested-With', 'XMLHttpRequest')
    si = json.loads(fetchlib.op.open(req, timeout=30).read().decode('utf-8'))
    print('signinfo', si.get('appId'))
    pause()

    # 文档信息
    st, body = api(si, f'/api/v5/document/info/{doc}', {'withPayInfo': 'true', 'withInTimePrice': 'true', 'withIdentity': 'true'}, url)
    pause()
    info = json.loads(body) if st == 200 else {}
    open(os.path.join(out, 'info.json'), 'w', encoding='utf-8').write(json.dumps(info, ensure_ascii=False, indent=1))
    stage = info.get('stageId', 4)

    # 预览
    st, body = api(si, '/api/v3/document/preview', {'documentId': doc, 'fullPreview': 'true'}, url)
    pause()
    open(os.path.join(out, 'preview.json'), 'w', encoding='utf-8').write(body)
    pv = json.loads(body)
    print('preview isFullPreview', pv.get('isFullPreview'))
    img_urls = []
    for f in pv.get('result', []):
        print(' file', f.get('fileId'), f.get('fileName'), 'pages', f.get('pageCount'), 'preview', f.get('previewCount'), f.get('type'))
        for u in f.get('images', []):
            img_urls.append((f.get('fileId'), u))

    # 文字
    st, body = api(si, f'/api/v4/document/text/{doc}', {'stageId': stage}, url)
    pause()
    open(os.path.join(out, 'text.json'), 'w', encoding='utf-8').write(body)
    print('text', st, len(body))

    # HTML 预览
    st, body = api(si, '/api/v3/document/html-preview-content', {'documentId': doc}, url)
    pause()
    open(os.path.join(out, 'html_preview.json'), 'w', encoding='utf-8').write(body)
    print('html preview', st, len(body))

    # 其他版本
    vers = []
    pm = info.get('paperMoreVersion', {})
    for g in pm.get('groups', []):
        for v in g.get('versions', []):
            if not v.get('isCurrent'):
                vers.append(v.get('documentId'))
    for v in vers:
        st, body = api(si, f'/api/v4/document/text/{v}', {'stageId': stage}, url)
        pause()
        open(os.path.join(out, f'text_{v}.json'), 'w', encoding='utf-8').write(body)
        print('alt', v, st, len(body))
        st, body = api(si, '/api/v3/document/preview', {'documentId': str(v), 'fullPreview': 'true'}, url)
        pause()
        open(os.path.join(out, f'preview_{v}.json'), 'w', encoding='utf-8').write(body)

    # 下载预览图（按页码命名 + sha256 去重 + manifest）
    os.makedirs(os.path.join(out, 'images'), exist_ok=True)
    manifest = {'documentId': doc, 'files': [], 'pages': [], 'duplicates': []}
    seen_hash = {}
    for f in pv.get('result', []):
        fid = f.get('fileId'); imgs = f.get('images', [])
        rec = {'fileId': fid, 'fileName': f.get('fileName'), 'type': f.get('type'),
               'pageCount': f.get('pageCount'), 'previewCount': f.get('previewCount'), 'fetched': 0}
        manifest['files'].append(rec)
        for idx, u in enumerate(imgs, 1):
            pm = re.search(r'/(\d+)\.[a-z]+(?:\?|$)', u)
            page_no = int(pm.group(1)) if pm else idx
            try:
                req = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/126.0 Mobile Safari/537.36'})
                d = urllib.request.urlopen(req, timeout=30).read()
                h = hashlib.sha256(d).hexdigest()
                if h in seen_hash:
                    manifest['duplicates'].append({'fileId': fid, 'page': page_no, 'same_as': seen_hash[h]})
                    pause(); continue
                seen_hash[h] = f'{fid}_{page_no:02d}'
                ext = '.svg' if b'<svg' in d[:300] else ('.jpg' if d[:2] == b'\xff\xd8' else '.png')
                fn = f'{fid}_{page_no:02d}{ext}'
                open(os.path.join(out, 'images', fn), 'wb').write(d)
                rec['fetched'] += 1
                manifest['pages'].append({'fileId': fid, 'page': page_no, 'file': fn, 'bytes': len(d), 'sha256': h})
                pause()
            except Exception as e:
                print('img err', fid, page_no, e)
    for rec in manifest['files']:
        print(f"file {rec['fileId']} {rec['fileName']}: pageCount={rec['pageCount']} previewCount={rec['previewCount']} fetched={rec['fetched']}")
    json.dump(manifest, open(os.path.join(out, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('pages', len(manifest['pages']), 'duplicates', len(manifest['duplicates']))
    print('done ->', out)

if __name__ == '__main__':
    main()
