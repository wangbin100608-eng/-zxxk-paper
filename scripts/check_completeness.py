#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_completeness.py <text.json> [readable_src.txt] [out.docx]
完整性验收：题号、答案数、解析数、源文本题号、docx 公式数/表格数。
用法示例：python3 check_completeness.py out/text.json readable_src.txt 完整试卷.docx
"""
import sys, json, re, zipfile

def main():
    if len(sys.argv) < 2:
        print(__doc__); return
    d = json.load(open(sys.argv[1], encoding='utf-8'))
    t = d.get('txtContent', '')
    qs = sorted(set(int(m.group(1)) for m in re.finditer(r'(?m)^\s*(\d{1,2})\.(?!\d)', t) if 1 <= int(m.group(1)) <= 40))
    print('text 长度:', len(t))
    print('题号:', qs, '共', len(qs), '题')
    print('【答案】:', t.count('【答案】'), ' 【解析】:', t.count('【解析】'))
    if len(sys.argv) > 2:
        src = open(sys.argv[2], encoding='utf-8').read()
        q2 = sorted(set(int(m.group(1)) for m in re.finditer(r'(?m)^\*\*(\d{1,2})\.', src) if 1 <= int(m.group(1)) <= 40))
        print('源文本题号:', q2, '共', len(q2), '题')
        print('源文本 【答案】:', src.count('【答案】'), ' 【解析】:', src.count('【解析】'))
    if len(sys.argv) > 3:
        try:
            s = zipfile.ZipFile(sys.argv[3]).read('word/document.xml').decode('utf-8')
            print('docx oMath:', s.count('<m:oMath'), ' 表格:', s.count('<w:tbl>'), ' 段落:', s.count('<w:p '))
        except Exception as e:
            print('docx 读取失败:', e)
    print('验收要点：题号 1..N 齐全且不重复；答案数 = 解析数 = 题数；源文本题号与 text 接口一致；docx 里 oMath > 0。')

if __name__ == '__main__':
    main()
