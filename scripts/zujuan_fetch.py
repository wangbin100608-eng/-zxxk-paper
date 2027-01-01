#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""zujuan_fetch.py <zujuan_url> [out_dir]
组卷网（zujuan.xkw.com）试卷页抓取：Playwright 无头 Chromium 过 alicfw + 阿里云 WAF，
从 window.__NUXT__ 取试卷数据（题目、答案、解析），下载题目图片。
产出：nuxt.json、paper.json、images/、paper.html（可读版）
依赖：pip install playwright && playwright install chromium
"""
import sys, os, re, json, hashlib, urllib.request

UA = 'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Mobile Safari/537.36'
IMG_RE = re.compile(r'<img[^>]+src="([^"]+)"')

def dl_images(html, out):
    os.makedirs(os.path.join(out, 'images'), exist_ok=True)
    mapping = {}
    for u in set(IMG_RE.findall(html)):
        try:
            req = urllib.request.Request(u, headers={'User-Agent': UA, 'Referer': 'https://zujuan.xkw.com/'})
            d = urllib.request.urlopen(req, timeout=30).read()
            ext = '.png' if d[:4] == b'\x89PNG' else ('.jpg' if d[:2] == b'\xff\xd8' else '.bin')
            name = hashlib.sha256(u.encode()).hexdigest()[:16] + ext
            open(os.path.join(out, 'images', name), 'wb').write(d)
            mapping[u] = 'images/' + name
        except Exception as e:
            print('img err', u[:80], e)
    return mapping

def main():
    if len(sys.argv) < 2:
        print(__doc__); return
    url = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else 'zujuan_out'
    os.makedirs(out, exist_ok=True)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True, args=['--no-sandbox'])
        ctx = b.new_context(user_agent=UA, viewport={'width': 390, 'height': 844})
        pg = ctx.new_page()
        pg.goto(url, wait_until='domcontentloaded', timeout=60000)
        raw = ''
        for _ in range(30):
            pg.wait_for_timeout(1000)
            try:
                raw = pg.evaluate("() => window.__NUXT__ ? JSON.stringify(window.__NUXT__) : ''")
            except Exception:
                raw = ''
            if raw and 'quesList' in raw:
                break
        if not raw:
            print('没取到 __NUXT__'); b.close(); return
        open(os.path.join(out, 'nuxt.json'), 'w', encoding='utf-8').write(raw)
        n = json.loads(raw)
        paper = None
        for item in (n.get('data') or []):
            if isinstance(item, dict) and isinstance(item.get('paper'), dict):
                paper = item['paper']; break
        if not paper:
            print('没找到 paper 数据'); b.close(); return
        qs = paper.get('quesList') or []
        print('title:', paper.get('title'))
        print('quesCount:', paper.get('quesCount'), 'list:', len(qs))
        json.dump(paper, open(os.path.join(out, 'paper.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        allhtml = '\n'.join((q.get('quesBody') or '') + (q.get('quesParse') or '') for q in qs)
        mapping = dl_images(allhtml, out)
        for q in qs:
            for k in ('quesBody', 'quesAnswer', 'quesParse'):
                v = q.get(k) or ''
                for u, local in mapping.items():
                    v = v.replace(u, local)
                q[k] = v
        parts = ['<!doctype html><meta charset="utf-8"><title>%s</title>' % (paper.get('title') or ''),
                 '<h1>%s</h1>' % (paper.get('title') or '')]
        for i, q in enumerate(qs, 1):
            parts.append('<hr><h2>%d.（%s）</h2>' % (i, (q.get('quesType') or {}).get('name', '')))
            parts.append(q.get('quesBody') or '')
            parts.append('<p><b>' + (q.get('quesAnswer') or '') + '</b></p>')
            parts.append(q.get('quesParse') or '')
        open(os.path.join(out, 'paper.html'), 'w', encoding='utf-8').write('\n'.join(parts))
        print('images:', len(mapping))
        b.close()
    print('done ->', out)

if __name__ == '__main__':
    main()
