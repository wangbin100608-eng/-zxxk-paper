#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""batch_extract.py <links.xlsx> [out_root]
批量提取 xlsx「链接明细」里的全部链接：
  1) 学科网 /soft/<id>.html → zxxk_fetch.py；组卷网 zujuan → zujuan_fetch.py
  2) text.json 用 split_text 拆原卷/解析版，生成 Word（原卷 + 参考答案与解析，分页）
  3) soffice 转 PDF
  4) 输出 batch_report.md（逐条状态）
串行、限速（ZXXK_DELAY 默认 1.5s），不要并发。
"""
import os, sys, json, re, subprocess
import openpyxl

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import split_text as ST

def lines_of(text):
    out = []
    for ln in text.split('\n'):
        s = ln.strip()
        if not s: continue
        if re.match(r'^第\s*\d+\s*页\s*/\s*共\s*\d+\s*页', s): continue
        if '学科网（北京）股份有限公司' in s: continue
        if s == '$': continue
        out.append(s)
    return out

def build_docx(yuan, jie, out):
    from docx import Document
    import style_docx
    doc = Document()
    yl = lines_of(yuan); jl = lines_of(jie)
    i = 0
    while i < len(yl) and not re.match(r'^[一二三四五六七八九十]+、', yl[i]): i += 1
    for t in yl[:min(3, i)]:
        p = doc.add_paragraph(style='Heading 1'); p.add_run(t)
    for t in yl[min(3, i):i]: doc.add_paragraph(t)
    for ln in yl[i:]:
        if re.match(r'^[一二三四五六七八九十]+、', ln):
            p = doc.add_paragraph(style='Heading 2'); p.add_run(ln)
        else: doc.add_paragraph(ln)
    h = doc.add_paragraph(style='Heading 1'); h.add_run('参考答案与解析')
    j = 0
    while j < len(jl) and j < 6 and jl[j] in yl[:6]: j += 1
    for ln in jl[j:]:
        if re.match(r'^[一二三四五六七八九十]+、', ln):
            p = doc.add_paragraph(style='Heading 2'); p.add_run(ln)
        else: doc.add_paragraph(ln)
    doc.save(out)
    style_docx.style_docx(out)

def main():
    if len(sys.argv) < 2:
        print(__doc__); return
    xlsx = sys.argv[1]
    base = sys.argv[2] if len(sys.argv) > 2 else 'batch'
    os.makedirs(base, exist_ok=True)
    wb = openpyxl.load_workbook(xlsx, data_only=True)
    ws = wb['链接明细'] if '链接明细' in wb.sheetnames else wb.worksheets[0]
    rows = list(ws.iter_rows(values_only=True)); hdr = [str(c) for c in rows[0]]
    items = [dict(zip(hdr, r)) for r in rows[1:] if any(r)]
    env = dict(os.environ, ZXXK_DELAY=os.environ.get('ZXXK_DELAY', '1.5'))
    report = ['# 批量提取报告', '', '| # | 学校 | 学年 | 学科 | 链接 | 状态 |', '| --- | --- | --- | --- | --- | --- |']
    for i, d in enumerate(items, 1):
        link = str(d.get('链接', '')); school = str(d.get('学校', '')); year = str(d.get('学年', '')); subj = str(d.get('学科', ''))
        m = re.search(r'/soft/(\d+)\.html', link)
        if m:
            docid = m.group(1)
            out = os.path.join(base, f'{i:02d}_{docid}_{school}_{year}_{subj}')
            if not os.path.exists(os.path.join(out, 'text.json')):
                subprocess.run(['python3', os.path.join(HERE, 'zxxk_fetch.py'), link, out], env=env, timeout=900)
            t = json.load(open(os.path.join(out, 'text.json'), encoding='utf-8')).get('txtContent', '')
            y, j = ST.split_txt(t)
            status = '完整' if j.strip() else '不完整（无答案/文字截断）'
            if j.strip():
                build_docx(y, j, os.path.join(out, '完整试卷.docx'))
                subprocess.run(['soffice', '--headless', '--convert-to', 'pdf', '--outdir', out, os.path.join(out, '完整试卷.docx')], capture_output=True, timeout=300)
        else:
            out = os.path.join(base, f'{i:02d}_zujuan_{school}_{year}_{subj}')
            if not os.path.exists(os.path.join(out, 'paper.json')):
                subprocess.run(['python3', os.path.join(HERE, 'zujuan_fetch.py'), link, out], timeout=900)
            status = '组卷网（需单独校对版式）'
        report.append(f'| {i} | {school} | {year} | {subj} | {link} | {status} |')
        print(i, school, year, subj, status, flush=True)
    open(os.path.join(base, 'batch_report.md'), 'w', encoding='utf-8').write('\n'.join(report) + '\n')
    print('report ->', os.path.join(base, 'batch_report.md'))

if __name__ == '__main__':
    main()
