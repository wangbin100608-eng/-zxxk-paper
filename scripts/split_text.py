#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""split_text.py <text.json> [out_dir]
把 /api/v4/document/text 的 txtContent 拆成「原卷」和「解析版」两份文本。
txtContent 通常是：原卷全文（无【答案】）+ 解析版全文（题目 +【答案】+【解析】）首尾相接。
拆分点：第一个【答案】之前、与首行标题相同的最后一行（即解析版标题）。
"""
import sys, json, re, os

def main():
    if len(sys.argv) < 2:
        print(__doc__); return
    d = json.load(open(sys.argv[1], encoding='utf-8'))
    t = d.get('txtContent', '')
    lines = [l.strip() for l in t.split('\n') if l.strip()]
    title = lines[0] if lines else ''
    ans = t.find('【答案】')
    cut = -1
    if ans >= 0 and title:
        cut = t.rfind(title, 0, ans)
    if cut <= 0:
        cut = ans if ans > 0 else len(t)
    yuan, jie = t[:cut].strip(), t[cut:].strip()
    out = sys.argv[2] if len(sys.argv) > 2 else '.'
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, '原卷.txt'), 'w', encoding='utf-8').write(yuan)
    open(os.path.join(out, '解析版.txt'), 'w', encoding='utf-8').write(jie)
    print('原卷', len(yuan), '字；解析版', len(jie), '字；拆分点', cut)

if __name__ == '__main__':
    main()
