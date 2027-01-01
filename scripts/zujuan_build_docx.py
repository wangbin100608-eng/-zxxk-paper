# -*- coding: utf-8 -*-
import json, re, os, sys, hashlib, subprocess
sys.path.insert(0, '/root/.dsh/skills/zxxk-paper/scripts')
import style_docx

def map_img(html, d):
    def rep(m):
        u = m.group(1)
        base = hashlib.sha256(u.encode()).hexdigest()[:16]
        for ext in ('.png', '.jpg', '.bin'):
            p = os.path.join(d, 'images', base + ext)
            if os.path.exists(p):
                return 'src="images/%s"' % (base + ext)
        return m.group(0)
    return re.sub(r'src="([^"]+)"', rep, html)

def flatten_tables(html):
    def rep(m):
        cells = re.findall(r'<td[^>]*>(.*?)</td>', m.group(0), re.S)
        cells = [re.sub(r'<[^>]+>', '', c).strip() for c in cells]
        return '<p>' + '　'.join(c for c in cells if c) + '</p>'
    return re.sub(r'<table[^>]*>.*?</table>', rep, html, flags=re.S)

def wrap_bare(html):
    # pandoc 会把裸文本并入段落，这里不再逐段拆（之前会把 img 标签拆坏）
    return html

def build(d, out):
    paper = json.load(open(os.path.join(d, 'paper.json'), encoding='utf-8'))
    qs = paper.get('quesList') or []
    title = (paper.get('title') or '').strip()
    h = ['<!doctype html><meta charset="utf-8">']
    m = re.match(r'^(.*?)(\d{4}[-~～]\d{4}.*?)((?:语文|数学|英语|物理|化学|生物|政治|历史|地理)(?:试卷|试题))$', title)
    if m:
        for g in m.groups(): h.append('<h1>%s</h1>' % g)
    else:
        h.append('<h1>%s</h1>' % title)
    CN = '一二三四五六七八九十'
    last_type = None; sec = 0
    for i, q in enumerate(qs, 1):
        typ = (q.get('quesType') or {}).get('name', '')
        if typ and typ != last_type:
            sec += 1
            h.append('<h2>%s、%s</h2>' % (CN[sec-1] if sec <= 10 else str(sec), typ))
            last_type = typ
        body = map_img(flatten_tables(q.get('quesBody') or ''), d)
        body = body.strip()
        if body.startswith('<p'):
            k = body.find('>')
            body = body[:k+1] + '<b>%d.</b> ' % i + body[k+1:]
        else:
            body = '<p><b>%d.</b> %s</p>' % (i, body)
        h.append(wrap_bare(body))
        ans = (q.get('quesAnswer') or '').replace('<br/>', '\n').replace('<br />', '\n')
        ans = re.sub(r'<[^>]+>', '', ans).strip()
        h.append('<p><b>【答案】</b></p><p>%s</p>' % ans.replace('\n', '　'))
        parse = map_img(flatten_tables(q.get('quesParse') or ''), d)
        parse = re.sub(r'<br\s*/?>', '</p><p>', parse)
        h.append(wrap_bare(parse))
    tmp = out + '.html'
    open(tmp, 'w', encoding='utf-8').write('\n'.join(h))
    subprocess.run(['pandoc', tmp, '-o', out, '--from=html', '--resource-path', d], check=True)
    os.remove(tmp)
    style_docx.style_docx(out)

if __name__ == '__main__':
    d = sys.argv[1] if len(sys.argv) > 1 else '/root/workspace/batch/09_zujuan_省常中_2024-2025_地理'
    out = os.path.join(d, '完整试卷.docx')
    build(d, out)
    print('built', out, os.path.getsize(out))
