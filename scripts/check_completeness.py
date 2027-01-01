#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_completeness.py <text.json> [readable_src.txt] [out.docx]

完整性验收：
- 题号（顺序跟踪，支持「16 粤港澳…」无点题号、____36____ 嵌入式题号）
- 答案覆盖（分组答案「6. B 7. A」、无编号【答案】归当前题、【N题详解】）
- 源文本题号（readable_src 里的 **N.）
- docx 公式数 / 表格数
用法：python3 check_completeness.py out/text.json readable_src.txt 完整试卷.docx
"""
import sys, json, re, zipfile, os

Q = re.compile(r'^\s*(\d{1,2})(?:[\.．、]|\s)\s*(?=\S)')
EMB = re.compile(r'_{2,}\s*(\d{1,2})\s*_{2,}')
SEC = re.compile(r'^\s*(?:[一二三四五六七八九十]+、|第[一二三四五六七八九十]+部分)')

def scan(nums, text, embedded=False):
    cur = 0
    started = False
    for ln in text.split('\n'):
        if SEC.match(ln):
            started = True
        if not started:
            continue
        m = Q.match(ln)
        if m:
            n = int(m.group(1))
            if n == cur + 1:
                cur = n
                nums.append(n)
        for e in EMB.findall(ln):
            en = int(e)
            if cur + 1 <= en <= cur + 20:
                cur = en
                nums.append(en)

def analyze(y, j):
    qy = []
    scan(qy, y)
    if not qy:
        qy = sorted(set(int(m.group(1)) for m in re.finditer(r'(?m)^\s*(\d{1,2})(?:[\.．、]|\s)\s*(?=\S)', y) if 1 <= int(m.group(1)) <= 60))
    qy = sorted(set(qy) | set(int(x) for x in EMB.findall(y)))
    cur = 0
    started = False
    cov = set()
    lines = j.split('\n')
    for idx, ln in enumerate(lines):
        if SEC.match(ln):
            started = True
        if not started:
            continue
        m = Q.match(ln)
        if m:
            n = int(m.group(1))
            if n == cur + 1:
                cur = n
        for e in EMB.findall(ln):
            en = int(e)
            if cur + 1 <= en <= cur + 20:
                cur = en
        if '【答案】' in ln:
            rest = ln[ln.index('【答案】') + 4:] + '\n' + '\n'.join(lines[idx + 1:idx + 40])
            seg = re.split(r'【解析】|【分析】|【详解】|【\d{1,2}题详解】', rest)[0][:1500]
            nums = set(int(x) for x in re.findall(r'(?<![\d.])(\d{1,2})[\.．、]\s*(?=[A-Da-d\u4e00-\u9fff])', seg) if 1 <= int(x) <= 60)
            if nums:
                cov |= nums
            elif cur:
                cov.add(cur)
    cov |= set(int(m.group(1)) for m in re.finditer(r'【(\d{1,2})题详解】', j))
    return qy, cov

def main():
    if len(sys.argv) < 2:
        print(__doc__); return
    d = json.load(open(sys.argv[1], encoding='utf-8'))
    t = d.get('txtContent', '')
    # 原卷/解析拆分
    try:
        import split_text as ST
        y, j = ST.split_txt(t)
    except Exception:
        y, j = t, t
    qy, cov = analyze(y, j)
    miss = sorted(q for q in qy if q not in cov)
    print('text 长度:', len(t))
    print('原卷题号:', qy, '共', len(qy), '题')
    print('答案覆盖:', len(cov & set(qy)), '缺:', miss[:20])
    if len(sys.argv) > 2 and os.path.exists(sys.argv[2]):
        src = open(sys.argv[2], encoding='utf-8').read()
        q2 = sorted(set(int(m.group(1)) for m in re.finditer(r'(?m)^\*\*(\d{1,2})\.', src) if 1 <= int(m.group(1)) <= 60))
        print('源文本题号:', q2, '共', len(q2), '题')
    if len(sys.argv) > 3 and os.path.exists(sys.argv[3]):
        try:
            s = zipfile.ZipFile(sys.argv[3]).read('word/document.xml').decode('utf-8')
            print('docx oMath:', s.count('<m:oMath'), ' 表格:', s.count('<w:tbl>'), ' 段落:', s.count('<w:p '))
        except Exception as e:
            print('docx 读取失败:', e)
    print('验收要点：题号 1..N 齐全且不重复；答案覆盖所有题号；源文本题号与 text 接口一致；docx 里 oMath > 0。')

if __name__ == '__main__':
    main()
