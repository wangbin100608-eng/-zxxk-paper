# -*- coding: utf-8 -*-
import re, subprocess, sys, html as H

SRC = open(sys.argv[1] if len(sys.argv)>1 else 'readable_src.txt', encoding='utf-8').read()
OUT_MD = sys.argv[2] if len(sys.argv)>2 else 'docx_input.md'
OUT_DOCX = sys.argv[3] if len(sys.argv)>3 else '完整试卷.docx'

src = SRC
src = src.replace('√[Σ(x_{i}−xbar)^{2}·Σ(y_{i}−ybar)^{2}]', 'sqrt{Σ(x_{i}−xbar)^{2}·Σ(y_{i}−ybar)^{2}}')
src = src.replace('√(a^{2}+b^{2})', 'sqrt{a^{2}+b^{2}}')
src = src.replace('√(2^{2} − (√(2))^{2})', 'sqrt{2^{2} − (sqrt{2})^{2}}')
src = src.replace('√(1+x^{2})', 'sqrt{1+x^{2}}')
for a,b in [('C(8,4)','C_{8}^{4}'),('C(3,2)','C_{3}^{2}'),('C(5,2)','C_{5}^{2}'),
            ('C(3,3)','C_{3}^{3}'),('C(5,1)','C_{5}^{1}'),('C(6,k)','C_{6}^{k}'),('C(6,5)','C_{6}^{5}')]:
    src = src.replace(a,b)

def read_balanced(s, i):
    depth=0; j=i
    while j < len(s):
        if s[j]=='{': depth+=1
        elif s[j]=='}':
            depth-=1
            if depth==0: return s[i+1:j], j+1
        j+=1
    return s[i+1:], len(s)

def tokenize(s):
    atoms=[]; i=0; n=len(s)
    while i<n:
        if s.startswith('sqrt{', i):
            inner,j=read_balanced(s, i+4); atoms.append(('sqrt',inner)); i=j; continue
        if s.startswith('bar{', i):
            inner,j=read_balanced(s, i+3); atoms.append(('bar',inner)); i=j; continue
        if s.startswith('_{', i):
            inner,j=read_balanced(s, i+1); atoms.append(('sub',inner)); i=j; continue
        if s.startswith('^{', i):
            inner,j=read_balanced(s, i+1); atoms.append(('sup',inner)); i=j; continue
        if s.startswith('xbar', i): atoms.append(('ov','x')); i+=4; continue
        if s.startswith('ybar', i): atoms.append(('ov','y')); i+=4; continue
        if s.startswith('Abar', i): atoms.append(('ov','A')); i+=4; continue
        if s.startswith('Bbar', i): atoms.append(('ov','B')); i+=4; continue
        if s.startswith('yhat', i): atoms.append(('hat','y')); i+=4; continue
        if s.startswith('bhat', i): atoms.append(('hat','b')); i+=4; continue
        if s.startswith('ahat', i): atoms.append(('hat','a')); i+=4; continue
        m=re.match(r'向量([A-Za-z]{2})', s[i:])
        if m:
            atoms.append(('vec', m.group(1))); i += 2+len(m.group(1)); continue
        atoms.append(s[i]); i+=1
    return atoms

BOUNDARY = set(' =+−-<>≤≥≠≈∈∪∩·×÷~')
PUNCT = set('，。；：、！？,;:')

def is_cjk(ch):
    o=ord(ch)
    return (0x4e00<=o<=0x9fff) or (0x3400<=o<=0x4dbf) or (0x3000<=o<=0x303f) or (0xff00<=o<=0xffef)

def left_operand(out):
    i=len(out)-1
    while i>=0:
        at=out[i]
        if isinstance(at,str) and len(at)==1:
            ch=at
            if ch in ')]}':
                pairs={')':'(',']':'[','}':'{'}; op=pairs[ch]; depth=0; j=i
                while j>=0:
                    c=out[j]
                    if isinstance(c,str) and len(c)==1:
                        if c in ')]}': depth+=1
                        elif c in '([{':
                            depth-=1
                            if depth==0: break
                    j-=1
                if j<0: break
                i=j-1; continue
            if ch in '([{': break
            if ch=='|':
                j=i-1
                while j>=0 and not (isinstance(out[j],str) and out[j]=='|'): j-=1
                if j<0: break
                i=j-1; continue
            if ch.isspace() or ch in BOUNDARY or ch in PUNCT or is_cjk(ch): break
        i-=1
    return out[i+1:]

def right_operand(atoms, start):
    k=start; depth=0; res=[]; bar=False
    while k<len(atoms):
        at=atoms[k]
        if isinstance(at,str) and at=='|':
            bar = not bar; res.append(at); k+=1; continue
        if bar: res.append(at); k+=1; continue
        if isinstance(at,str) and len(at)==1:
            ch=at
            if ch in '([{': depth+=1; res.append(at); k+=1; continue
            if ch in ')]}':
                if depth==0: break
                depth-=1; res.append(at); k+=1; continue
            if depth==0 and (ch.isspace() or ch in BOUNDARY or ch in PUNCT or is_cjk(ch)): break
        res.append(at); k+=1
    return res,k

def extract_fractions(atoms):
    out=[]; i=0
    while i<len(atoms):
        a=atoms[i]
        if isinstance(a,str) and a=='/':
            while out and isinstance(out[-1],str) and out[-1].isspace(): out.pop()
            left=left_operand(out)
            if left: del out[len(out)-len(left):]
            k=i+1
            while k<len(atoms) and isinstance(atoms[k],str) and atoms[k].isspace(): k+=1
            right,k2=right_operand(atoms,k)
            if left and right:
                out.append(('frac',left,right)); i=k2; continue
            out.append('/'); i+=1; continue
        out.append(a); i+=1
    return out

LATEX_ESC = {'#':'\\#','$':'\\$','%':'\\%','&':'\\&','_':'\\_','{':'\\{','}':'\\}','~':'\\~','^':'\\^','\\':'\\backslash '}

def latex(atoms):
    atoms = extract_fractions(atoms)
    out=[]
    for a in atoms:
        if isinstance(a,str):
            ch=a
            if ch=='−': ch='-'
            out.append(LATEX_ESC.get(ch, ch))
        else:
            k=a[0]
            if k=='sub': out.append('_{'+latex(tokenize(a[1]))+'}')
            elif k=='sup': out.append('^{'+latex(tokenize(a[1]))+'}')
            elif k=='sqrt': out.append('\\sqrt{'+latex(tokenize(a[1]))+'}')
            elif k=='bar': out.append('\\overline{'+latex(tokenize(a[1]))+'}')
            elif k=='ov': out.append('\\overline{'+a[1]+'}')
            elif k=='hat': out.append('\\hat{'+a[1]+'}')
            elif k=='vec': out.append('\\overrightarrow{'+a[1]+'}')
            elif k=='frac': out.append('\\frac{'+latex(a[1])+'}{'+latex(a[2])+'}')
    return ''.join(out)

def md_escape(t):
    t=t.replace('\\','\\\\')
    for ch in '*_`[]#<>':
        t=t.replace(ch,'\\'+ch)
    return t

def md_of(text):
    """text -> pandoc markdown with $...$ math for markup atoms"""
    atoms=extract_fractions(tokenize(text))
    out=[]  # list of (kind, value): 't' text, 'm' math
    i=0
    while i<len(atoms):
        a=atoms[i]
        if isinstance(a,str):
            out.append(('t',a)); i+=1; continue
        k=a[0]
        if k in ('sub','sup'):
            # base: last text chars
            base=''
            # collect from out tail
            while out and out[-1][0]=='t':
                ch=out[-1][1]
                if ch in ')]':
                    # balanced group
                    depth=0; j=len(out)-1; group=[]
                    while j>=0:
                        c=out[j][1]
                        group.insert(0,out[j])
                        if c in ')]': depth+=1
                        elif c in '([':
                            depth-=1
                            if depth==0: break
                        j-=1
                    if depth==0 and j>=0:
                        for _ in range(len(group)): out.pop()
                        base=''.join(x[1] for x in group)
                        break
                    else: break
                elif ch in '([{':
                    break
                elif ch.isspace() or ch in BOUNDARY or ch in PUNCT or is_cjk(ch):
                    break
                else:
                    out.pop(); base=ch+base
            # collect consecutive scripts
            scripts=[]
            while i<len(atoms) and not isinstance(atoms[i],str) and atoms[i][0] in ('sub','sup'):
                scripts.append(atoms[i]); i+=1
            inner=''
            for sc in scripts:
                inner += ('_{' if sc[0]=='sub' else '^{') + latex(tokenize(sc[1])) + '}'
            out.append(('m', base+inner))
            continue
        # standalone math atom
        out.append(('m', latex([a]))); i+=1
    res=[]
    for kind,val in out:
        if kind=='t': res.append(md_escape(val))
        else: res.append('$'+val+'$')
    return ''.join(res)

lines = src.split('\n')
md=[]; i=0
while i < len(lines):
    ln=lines[i]
    if ln.startswith('# '):
        md.append('# '+md_of(ln[2:])); i+=1
    elif ln.startswith('## '):
        md.append('## '+md_of(ln[3:])); i+=1
    elif ln.startswith('> '):
        buf=[]
        while i<len(lines) and lines[i].startswith('> '):
            buf.append(md_of(lines[i][2:])); i+=1
        md.append('> '+'  \n> '.join(buf))
    elif ln.strip()=='---':
        md.append('---'); i+=1
    elif ln.startswith('|') and ln.rstrip().endswith('|'):
        rows=[]
        while i<len(lines) and lines[i].startswith('|') and lines[i].rstrip().endswith('|'):
            rows.append(lines[i]); i+=1
        cells=[[c.strip() for c in r.strip('|').split('|')] for r in rows]
        cells=[c for c in cells if not all(set(x)<=set('-: ') for x in c)]
        t=[]
        for idx,row in enumerate(cells):
            t.append('| '+' | '.join(md_of(c) for c in row)+' |')
            if idx==0:
                t.append('| '+' | '.join(['---']*len(row))+' |')
        md.append('\n'.join(t))
    elif ln.strip()=='':
        i+=1
    elif ln.startswith('![') and '](' in ln:
        md.append(ln); i+=1
    else:
        parts=ln.split('**'); segs=[]
        for idx,p in enumerate(parts):
            if p=='': continue
            h=md_of(p)
            segs.append('**'+h+'**' if idx%2==1 else h)
        md.append(''.join(segs))
        i+=1

mdtext='\n\n'.join(md)+'\n'
open(OUT_MD,'w',encoding='utf-8').write(mdtext)
print('md', len(mdtext), 'math $ count', mdtext.count('$'))
subprocess.run(['pandoc', OUT_MD, '-o', OUT_DOCX, '--from=markdown+tex_math_dollars+pipe_tables'], check=True)
print('docx written', OUT_DOCX)
try:
    import style_docx
    style_docx.style_docx(OUT_DOCX)
    print('styled (exam layout)')
except Exception as e:
    print('style skipped:', e)
