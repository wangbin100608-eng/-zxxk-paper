#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""style_docx.py <in.docx> [out.docx]
把 pandoc 生成的 docx 套成「学科网原卷」版式（对照预览 SVG 量出来的参数）：
  A4；页边距 上 2.5 / 下 2.3 / 左右 1.9 cm
  正文：宋体（西文 Times New Roman）10.5pt（五号），1.5 倍行距，段前段后 0
  大标题：宋体加粗 16pt（三号）居中；小节标题（一、二、三、四）：宋体加粗 10.5pt
  表格：黑色细边框
依赖 python-docx（pip install python-docx）
"""
import sys
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

def _set_font(obj, size=None, bold=None, color=(0, 0, 0), east='宋体', ascii_font='Times New Roman'):
    f = obj.font
    f.name = ascii_font
    rpr = obj.element.get_or_add_rPr()
    rfonts = rpr.find(qn('w:rFonts'))
    if rfonts is None:
        rfonts = OxmlElement('w:rFonts'); rpr.append(rfonts)
    for attr in ('w:asciiTheme', 'w:hAnsiTheme', 'w:eastAsiaTheme', 'w:cstheme'):
        if rfonts.get(qn(attr)) is not None:
            del rfonts.attrib[qn(attr)]
    rfonts.set(qn('w:ascii'), ascii_font)
    rfonts.set(qn('w:hAnsi'), ascii_font)
    rfonts.set(qn('w:eastAsia'), east)
    rfonts.set(qn('w:cs'), ascii_font)
    if size is not None: f.size = Pt(size)
    if bold is not None: f.bold = bold
    if color is not None:
        f.color.rgb = RGBColor(*color)
        c = rpr.find(qn('w:color'))
        if c is not None:
            for attr in ('w:themeColor', 'w:themeShade', 'w:themeTint'):
                if c.get(qn(attr)) is not None:
                    del c.attrib[qn(attr)]


import re as _re
_MARK = _re.compile(r'\[\[(/?)([duwb])\]\]')

def _apply_markers(par):
    """源文本里的 [[d]]..[[/d]] 着重号、[[u]] 下划线、[[w]] 波浪线、[[b]] 加粗。"""
    from copy import deepcopy
    for run in list(par.runs):
        t = run.text
        if '[[' not in t or not _MARK.search(t):
            continue
        state = set(); segs = []; pos = 0
        for m in _MARK.finditer(t):
            if m.start() > pos:
                segs.append((t[pos:m.start()], set(state)))
            closing, kind = m.group(1) == '/', m.group(2)
            if closing: state.discard(kind)
            else: state.add(kind)
            pos = m.end()
        if pos < len(t):
            segs.append((t[pos:], set(state)))
        if not segs:
            continue
        r = run._r
        parent = r.getparent()
        idx = list(parent).index(r)
        parent.remove(r)
        for i, (seg, st) in enumerate(segs):
            if not seg:
                continue
            nr = deepcopy(r)
            for el in nr.findall(qn('w:t')):
                nr.remove(el)
            te = OxmlElement('w:t'); te.set(qn('xml:space'), 'preserve'); te.text = seg
            nr.append(te)
            rpr = nr.find(qn('w:rPr'))
            if rpr is None:
                rpr = OxmlElement('w:rPr'); nr.insert(0, rpr)
            if 'd' in st:
                em = OxmlElement('w:em'); em.set(qn('w:val'), 'dot'); rpr.append(em)
            if 'u' in st:
                u = OxmlElement('w:u'); u.set(qn('w:val'), 'single'); rpr.append(u)
            if 'w' in st:
                u = OxmlElement('w:u'); u.set(qn('w:val'), 'wave'); rpr.append(u)
            if 'b' in st:
                rpr.append(OxmlElement('w:b'))
            parent.insert(idx, nr); idx += 1

def _add_field(par, instr, placeholder='1'):
    r = par.add_run()
    f1 = OxmlElement('w:fldChar'); f1.set(qn('w:fldCharType'), 'begin')
    it = OxmlElement('w:instrText'); it.set(qn('xml:space'), 'preserve'); it.text = instr
    f2 = OxmlElement('w:fldChar'); f2.set(qn('w:fldCharType'), 'separate')
    t = OxmlElement('w:t'); t.text = placeholder
    f3 = OxmlElement('w:fldChar'); f3.set(qn('w:fldCharType'), 'end')
    for el in (f1, it, f2, t, f3):
        r._r.append(el)
    return r

def _split_title(doc):
    """首个 Heading 1（整卷标题）按「学校 / 学年+考试名+年级 / 学科试卷」拆成三行居中。"""
    for p in doc.paragraphs:
        if p.style is not None and (p.style.name == 'Heading 1'):
            t = p.text.strip()
            if '学年' in t and ('试卷' in t or '试题' in t):
                toks = t.split()
                if len(toks) >= 3:
                    l1, l3, l2 = toks[0], toks[-1], ''.join(toks[1:-1])
                    for r in list(p.runs):
                        r._r.getparent().remove(r._r)
                    r1 = p.add_run(l1); r1.add_break()
                    r2 = p.add_run(l2); r2.add_break()
                    p.add_run(l3)
                    for r in p.runs:
                        _set_font(r, size=16, bold=True)
            break

def _footer(doc):
    for sec in doc.sections:
        f = sec.footer
        f.is_linked_to_previous = False
        par = f.paragraphs[0] if f.paragraphs else f.add_paragraph()
        for r in list(par.runs):
            r._r.getparent().remove(r._r)
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        par.add_run('第 ')
        _add_field(par, ' PAGE ', '1')
        par.add_run(' 页 / 共 ')
        _add_field(par, ' NUMPAGES ', '1')
        par.add_run(' 页')
        for rr in par.runs:
            _set_font(rr, size=10.5, bold=False)

def _borders(table):
    """按源卷 HTML：外框 0.75pt、内线 0.5pt、单元格内边距 3.75pt/5.62pt、垂直居中、文字居中。"""
    from docx.enum.table import WD_ALIGN_VERTICAL
    tblPr = table._tbl.tblPr
    old = tblPr.find(qn('w:tblBorders'))
    if old is not None:
        tblPr.remove(old)
    borders = OxmlElement('w:tblBorders')
    for edge, sz in (('top', 6), ('left', 6), ('bottom', 6), ('right', 6),
                     ('insideH', 4), ('insideV', 4)):
        el = OxmlElement(f'w:{edge}')
        el.set(qn('w:val'), 'single'); el.set(qn('w:sz'), str(sz))
        el.set(qn('w:space'), '0'); el.set(qn('w:color'), '000000')
        borders.append(el)
    tblPr.append(borders)
    old = tblPr.find(qn('w:tblCellMar'))
    if old is not None:
        tblPr.remove(old)
    mar = OxmlElement('w:tblCellMar')
    for edge, w in (('top', 75), ('left', 112), ('bottom', 75), ('right', 112)):
        el = OxmlElement(f'w:{edge}')
        el.set(qn('w:w'), str(w)); el.set(qn('w:type'), 'dxa')
        mar.append(el)
    tblPr.append(mar)
    table.alignment = 1  # center
    for row in table.rows:
        for cell in row.cells:
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            for p in cell.paragraphs:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.line_spacing = 1.5

def _images(doc):
    """图片：段落居中；超过版心宽度按比例缩到版心宽。"""
    for sec in doc.sections:
        text_w = sec.page_width - sec.left_margin - sec.right_margin
        for sh in doc.inline_shapes:
            if sh.width and sh.width > text_w:
                ratio = text_w / sh.width
                sh.width = int(sh.width * ratio)
                if sh.height:
                    sh.height = int(sh.height * ratio)
    for p in doc.paragraphs:
        if p._p.xpath('.//w:drawing'):
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER


import math as _math
from docx.shared import Pt as _Pt
from docx.enum.text import WD_LINE_SPACING as _WDL

def _estimate_height_pt(paras):
    """估算一组段落的高度（pt）：中文按每行 42 字、行高 23.4pt，图片按 170pt。"""
    total = 0.0
    for p in paras:
        if p._p.xpath('.//w:drawing'):
            total += 170.0
            continue
        t = (p.text or '').strip()
        if not t:
            total += 23.4
            continue
        lines = max(1, _math.ceil(len(t) / 42))
        total += lines * 23.4
    return total

def _essay_gap(doc):
    """数学卷：解答题（四、解答题）题与题之间空出约一道题的空白。"""
    # 只对数学卷生效
    title = ''
    for p in doc.paragraphs[:6]:
        if p.style is not None and p.style.name in ('Heading 1', 'Title'):
            title = p.text
            break
    if '数学' not in title:
        return False
    paras = list(doc.paragraphs)
    start = None
    for i, p in enumerate(paras):
        if p.style is not None and p.style.name == 'Heading 2' and '解答题' in p.text:
            start = i
            break
    if start is None:
        return False
    end = len(paras)
    for j in range(start + 1, len(paras)):
        st = paras[j].style.name if paras[j].style else ''
        if st in ('Heading 1', 'Heading 2'):
            end = j
            break
    blocks = []
    cur = None
    for k in range(start + 1, end):
        t = paras[k].text.strip()
        m = _re.match(r'^(\d{1,2})[\.．]', t)
        if m:
            if cur:
                blocks.append((cur[0], k - 1))
            cur = (k,)
    if cur:
        blocks.append((cur[0], end - 1))
    # 在每道题（除最后一题）之后插入空白段，高度 = 该题高度
    for a, b in blocks[:-1]:
        h = _estimate_height_pt(paras[a:b + 1])
        from docx.text.paragraph import Paragraph as _Para
        _new = OxmlElement('w:p')
        paras[b]._p.addnext(_new)
        newp = _Para(_new, paras[b]._parent)
        newp.paragraph_format.line_spacing = _Pt(h)
        newp.paragraph_format.line_spacing_rule = _WDL.EXACTLY
        newp.paragraph_format.space_before = _Pt(0)
        newp.paragraph_format.space_after = _Pt(0)
    return len(blocks) > 1


def _answer_page_break(doc):
    """原卷最后一页与答案/解析第一页不要在同一页：答案标题前分页。"""
    for p in doc.paragraphs:
        if p.style is not None and p.style.name in ('Heading 1', 'Heading 2'):
            t = (p.text or '').strip()
            if ('参考答案' in t or '答案与解析' in t or '答案及解析' in t) and len(t) < 30:
                p.paragraph_format.page_break_before = True

def style_docx(path, out=None):
    doc = Document(path)
    for sec in doc.sections:
        sec.page_width = Cm(21.0); sec.page_height = Cm(29.7)
        sec.top_margin = Cm(2.5); sec.bottom_margin = Cm(2.3)
        sec.left_margin = Cm(1.9); sec.right_margin = Cm(1.9)

    styles = {st.name: st for st in doc.styles}
    for name in ('Normal', 'Body Text', 'First Paragraph', 'Compact'):
        st = styles.get(name)
        if st is None: continue
        _set_font(st, size=10.5, bold=False)
        pf = st.paragraph_format
        pf.line_spacing = 1.5
        pf.space_before = Pt(0); pf.space_after = Pt(0)
    for name, size, align in (('Heading 1', 16, WD_ALIGN_PARAGRAPH.CENTER),
                              ('Title', 16, WD_ALIGN_PARAGRAPH.CENTER),
                              ('Heading 2', 10.5, WD_ALIGN_PARAGRAPH.LEFT),
                              ('Heading 3', 10.5, WD_ALIGN_PARAGRAPH.LEFT)):
        st = styles.get(name)
        if st is None: continue
        _set_font(st, size=size, bold=True)
        st.paragraph_format.alignment = align
        st.paragraph_format.space_before = Pt(0)
        st.paragraph_format.space_after = Pt(0)
        st.paragraph_format.line_spacing = 1.5
    if 'Block Text' in styles:
        _set_font(styles['Block Text'], size=10.5, bold=False)

    # 段落级：去掉标题样式自带的大间距；正文两端对齐（源卷 text-align:justify）
    for p in doc.paragraphs:
        _apply_markers(p)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.5
        txt = p.text.strip()
        if txt.startswith('命题'):
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for r in p.runs:
                _set_font(r, size=12, bold=True)
        elif txt.startswith('说明'):
            for r in p.runs:
                _set_font(r, size=10.5, bold=True)
        elif p.style is not None and p.style.name in ('Body Text', 'First Paragraph', 'Compact'):
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    for t in doc.tables:
        _borders(t)
    _images(doc)
    _split_title(doc)
    _footer(doc)
    _essay_gap(doc)
    _answer_page_break(doc)

    doc.save(out or path)

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(0)
    style_docx(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
    print('styled', sys.argv[1])
