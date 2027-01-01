#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_completeness.py <text.json> [readable_src.txt] [out.docx]
完整性验收：题号（含 ____36____ 这类嵌入式空号）、答案覆盖（含分组答案如「6. B 7. A」）、
解析覆盖（【N题详解】）、源文本题号、docx 公式数/表格数。
用法：python3 check_completeness.py out/text.json readable_src.txt 完整试卷.docx
"""
import sys, json, re, zipfile

def nums_in(s, lo=1, hi=99):
    return set(int(m.group(1)) for m in re.finditer(r'(?<![\dA-Za-z])(\d{1,2})\s*[\.．、]', s) if lo <= int(m.group(1)) <= hi)

def main():
    if len(sys.argv) < 2:
        print(__doc__); return
    d = json.load(open(sys.argv[1], encoding='utf-8'))
    t = d.get('txtContent', '')
    qs = sorted(set(int(m.group(1)) for m in re.finditer(r'(?m)^\s*(\d{1,2})(?:[\.．、]|\s)\s*(?=\S)', t) if 1 <= int(m.group(1)) <= 60))
    emb = sorted(set(int(m.group(1)) for m in re.finditer(r'_{2,}\s*(\d{1,2})\s*_{2,}', t) if 1 <= int(m.group(1)) <= 60))
    allq = sorted(set(qs) | set(emb))
    print('text 长度:', len(t))
    print('题号:', allq, '共', len(allq), '题')
    print('【答案】:', t.count('【答案】'), ' 【解析】:', t.count('【解析】'))
    # 答案覆盖：分组答案 + 【N题详解】
    ans = set()
    for m in re.finditer(r'【答案】(.{0,600}?)(?=【解析】|【分析】|【详解】|【\d+题详解】|$)', t, re.S):
        ans |= nums_in(m.group(1))
    ans |= set(int(m.group(1)) for m in re.finditer(r'【(\d{1,2})题详解】', t))
    ans |= emb
    missing = [q for q in allq if q not in ans]
    print('答案覆盖题号:', len(ans), ' 缺:', missing[:20])
    if len(sys.argv) > 2:
        src = open(sys.argv[2], encoding='utf-8').read()
        q2 = sorted(set(int(m.group(1)) for m in re.finditer(r'(?m)^\*\*(\d{1,2})\.', src) if 1 <= int(m.group(1)) <= 60))
        print('源文本题号:', q2, '共', len(q2), '题')
    if len(sys.argv) > 3:
        try:
            s = zipfile.ZipFile(sys.argv[3]).read('word/document.xml').decode('utf-8')
            print('docx oMath:', s.count('<m:oMath'), ' 表格:', s.count('<w:tbl>'), ' 段落:', s.count('<w:p '))
        except Exception as e:
            print('docx 读取失败:', e)
    print('验收要点：题号 1..N 齐全且不重复；答案覆盖所有题号；源文本题号与 text 接口一致；docx 里 oMath > 0。')

if __name__ == '__main__':
    main()
