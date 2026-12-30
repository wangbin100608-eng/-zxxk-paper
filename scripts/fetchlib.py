import urllib.request, urllib.parse, http.cookiejar, re, json, subprocess, gzip, sys, os

UA="Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Mobile Safari/537.36"
cj=http.cookiejar.CookieJar()
op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
op.addheaders=[('User-Agent',UA),
 ('Accept','text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8'),
 ('Accept-Language','zh-CN,zh;q=0.9,en;q=0.8'),
 ('Upgrade-Insecure-Requests','1'),
 ('Sec-Fetch-Site','none'),('Sec-Fetch-Mode','navigate'),('Sec-Fetch-User','?1'),('Sec-Fetch-Dest','document')]

def setck(name,value,domain='www.zxxk.com'):
    cj.set_cookie(http.cookiejar.Cookie(version=0,name=name,value=value,port=None,port_specified=False,domain=domain,domain_specified=False,domain_initial_dot=False,path='/',path_specified=True,secure=True,expires=None,discard=False,comment=None,comment_url=None,rest={},rfc2109=False))

def raw_get(url, referer=None):
    req=urllib.request.Request(url)
    if referer: req.add_header('Referer',referer)
    r=op.open(req,timeout=30)
    data=r.read()
    if r.headers.get('Content-Encoding')=='gzip': data=gzip.decompress(data)
    ct=r.headers.get('Content-Type','')
    return r.geturl(), data, ct

def solve_alicfw(html, href=None):
    p0=re.search(r'parm_0"\s+value=\s*(-?\d+)',html); p1=re.search(r'parm_1"\s+value=\s*(-?\d+)',html)
    if not p0 or not p1: return False
    here=os.path.dirname(os.path.abspath(__file__))
    scripts=re.findall(r'<script[^>]*>(.*?)</script>',html,re.S)
    if scripts:
        open(os.path.join(here,'challenge.js'),'w',encoding='utf-8').write(max(scripts,key=len))
    cfg=json.dumps({"p0":p0.group(1),"p1":p1.group(1),"w":390,"h":844,"href":href or ''})
    ck=json.loads(subprocess.check_output(['node',os.path.join(here,'solve.js'),cfg]).decode())
    host=urllib.parse.urlparse(href).hostname if href else 'www.zxxk.com'
    for k,v in ck.items(): setck(k,v,host)
    return True

def solve_acw(html, href=None):
    scripts=re.findall(r'<script[^>]*>(.*?)</script>',html,re.S)
    ta=re.search(r'<textarea id="renderData"[^>]*>(.*?)</textarea>',html,re.S)
    open('renderdata.txt','w',encoding='utf-8').write(ta.group(1) if ta else '')
    for i,s in enumerate(scripts): open(f'waf_script_{i}.js','w',encoding='utf-8').write(s)
    here=os.path.dirname(os.path.abspath(__file__))
    out=subprocess.check_output(['node',os.path.join(here,'waf_run.js'),href or '']).decode().strip().split('\n')[-1]
    ck=json.loads(out)
    host=urllib.parse.urlparse(href).hostname if href else 'www.zxxk.com'
    for k,v in ck.items(): setck(k,v,host)
    return True

def get(url, referer=None, max_attempts=10, as_text=True):
    for attempt in range(max_attempts):
        final, data, ct = raw_get(url, referer)
        text = data.decode('utf-8','replace') if as_text else None
        if as_text:
            if 'parm_0' in text and 'alicfw' in text:
                solve_alicfw(text, url); continue
            if 'renderData' in text and 'acw_sc__v2' in text:
                solve_acw(text, url); continue
            if 'sceneId' in text and 'aliyun_waf' in text:
                print('CAPTCHA BLOCKED', url, file=sys.stderr); return None
            return text
        else:
            return data, ct
    return None
