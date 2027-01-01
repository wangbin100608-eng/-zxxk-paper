#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""html_preview_docx.py <html_preview.json> [out.docx]
把 /api/v3/document/html-preview-content 的 HTML（含 base64 公式图/配图）转成带图 Word：
  去掉页眉页脚 div、3x3 水印图、「学科网（北京）股份有限公司」字样 → pandoc html→docx → style_docx 套版式。
用法：python3 html_preview_docx.py out/html_preview.json 原卷_带图.docx
"""
import sys, json, re, subprocess, os

HERE = os.path.dirname(os.path.abspath(__file__))

def clean(html):
    h = re.sub(r'<div style="-aw-headerfooter-type:(header|footer)-primary[^>]*>.*?</div>', '', html, flags=re.S)
    h = re.sub(r'<img[^>]*width="(?:[1-5])"[^>]*height="(?:[1-5])"[^>]*>', '', h)
    h = re.sub(r'<span[^>]*>学科网（北京）股份有限公司</span>', '', h)
    # 注意：所有公式图的 alt 都是“学科网…”，不能按 alt 过滤
    return h

def main():
    if len(sys.argv) < 2:
        print(__doc__); return
    raw = json.load(open(sys.argv[1], encoding='utf-8'))
    html = raw if isinstance(raw, str) else json.dumps(raw, ensure_ascii=False)
    out = sys.argv[2] if len(sys.argv) > 2 else 'html_preview.docx'
    tmp = out + '.html'
    open(tmp, 'w', encoding='utf-8').write(clean(html))
    subprocess.run(['pandoc', tmp, '-o', out, '--from=html'], check=True)
    os.remove(tmp)
    try:
        sys.path.insert(0, HERE)
        import style_docx
        style_docx.style_docx(out)
        print('styled')
    except Exception as e:
        print('style skipped:', e)
    print('written', out)

if __name__ == '__main__':
    main()
