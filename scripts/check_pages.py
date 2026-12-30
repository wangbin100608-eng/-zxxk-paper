#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_pages.py <manifest.json>
核对预览页：每份文件拿到 X 页 / 共 Y 页、页码是否连续、有没有重复内容。
"""
import sys, json
from collections import defaultdict

def main():
    if len(sys.argv) < 2:
        print(__doc__); return
    d = json.load(open(sys.argv[1], encoding='utf-8'))
    files = d.get('files', [])
    pages = d.get('pages', [])
    dups = d.get('duplicates', [])
    by = defaultdict(list)
    for p in pages:
        by[p.get('fileId')].append(p.get('page'))
    all_ok = True
    for f in files:
        fid = f.get('fileId')
        got = sorted(x for x in by.get(fid, []) if x is not None)
        total = f.get('pageCount'); prev = f.get('previewCount')
        print(f"{fid} {f.get('fileName')}: 拿到 {len(got)}/{total} 页（公开预览 {prev} 页）")
        if got:
            cont = got == list(range(1, len(got) + 1))
            print('   页码:', got, '连续' if cont else '不连续/有缺口')
            if not cont: all_ok = False
        if len(got) != prev:
            print('   ！公开预览页没有全部拿到'); all_ok = False
    if dups:
        print('重复内容:', len(dups), dups[:10])
    print('总页数', len(pages), '重复条目', len(dups))
    print('公开预览页齐全:', all_ok)

if __name__ == '__main__':
    main()
