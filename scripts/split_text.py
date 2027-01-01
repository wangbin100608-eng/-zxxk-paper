#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""split_text.py <text.json> [out_dir]
把 /api/v4/document/text 的 txtContent 拆成「原卷」和「解析版」两份文本。
不同卷拼接顺序不同：
  - 有的「原卷 + 解析版」（如 56373386）
  - 有的「解析版 + 原卷」（如 56510862，后半段标题重复且无【答案】）
按标题重复分段，按段里【答案】数量判断哪段是原卷、哪段是解析版。
"""
import sys, json, os, re

def split_txt(t):
    lines = [l.strip() for l in t.split('\n') if l.strip()]
    title = lines[0] if lines else ''
    clean = re.sub(r'(?m)^\s*第\s*1\s*页\s*/\s*共\s*\d+\s*页.*$', '', t)
    clean = re.sub(r'学科网（北京）股份有限公司', '', clean)
    positions = [m.start() for m in re.finditer(re.escape(title[:18]), clean)] if len(title) >= 6 else []
    segs = []
    if len(positions) >= 2:
        segs.append(clean[positions[0]:positions[1]])
        segs.append(clean[positions[1]:])
    else:
        ans = clean.find('【答案】')
        cut = clean.rfind(title, 0, ans) if (ans >= 0 and title) else -1
        if cut <= 0: cut = ans if ans > 0 else len(clean)
        segs = [clean[:cut], clean[cut:]]
    yuan_segs = [s for s in segs if s.count('【答案】') == 0]
    jie_segs = [s for s in segs if s.count('【答案】') > 0]
    yuan = (yuan_segs[-1] if yuan_segs else segs[0]).strip()
    jie = (jie_segs[0] if jie_segs else segs[-1]).strip()
    return yuan, jie

def main():
    if len(sys.argv) < 2:
        print(__doc__); return
    d = json.load(open(sys.argv[1], encoding='utf-8'))
    yuan, jie = split_txt(d.get('txtContent', ''))
    out = sys.argv[2] if len(sys.argv) > 2 else '.'
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, '原卷.txt'), 'w', encoding='utf-8').write(yuan)
    open(os.path.join(out, '解析版.txt'), 'w', encoding='utf-8').write(jie)
    print(f'原卷 {len(yuan)} 字（答案 {yuan.count("【答案】")}）；解析版 {len(jie)} 字（答案 {jie.count("【答案】")}）')

if __name__ == '__main__':
    main()
