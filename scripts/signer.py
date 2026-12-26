import json, hashlib, subprocess, base64, time, math

def char_result(t, n):
    # isFirstMove: t % 3 > ceil(3/2)=2  -> always False
    is_first = (t % 3) > math.ceil(3/2)
    def and_or_result(a,b):
        return (a & b) if (a % 2 == 0) else (a | b)
    def move_result(code):
        return code >> (code % 4)
    if is_first:
        c = move_result(t)
        for ch in str(c):
            c += and_or_result(ord(ch), n)
        return c
    else:
        c = and_or_result(t, n)
        for ch in str(c):
            c += move_result(ord(ch))
        return c

def aes_index(appId, aesList):
    part = appId.split('|')[1]
    r = 0
    for d,ch in enumerate(part):
        l = ord(ch)
        t = ord(part[d+1]) if d < len(part)-1 else (l-88 if l > 88 else 66)
        r += l
        r += char_result(l, t)
    return r % len(aesList)

def decrypt_secret(secret_b64, key, iv):
    # AES-CBC, ZeroPadding -> use -nopad and strip trailing zeros
    p = subprocess.run(['openssl','enc','-d','-aes-128-cbc','-K',key.encode().hex(),'-iv',iv.encode().hex(),'-nopad'],
                       input=base64.b64decode(secret_b64), capture_output=True)
    if p.returncode != 0:
        raise RuntimeError(p.stderr.decode())
    return p.stdout.rstrip(b'\x00').decode('utf-8', 'replace')

def make_sign(signinfo, data_str, ts=None):
    appId = signinfo['appId']; aesList = signinfo['aesKeys']
    idx = aes_index(appId, aesList)
    aes = aesList[idx]
    secret = decrypt_secret(signinfo['secret'], aes['key'], aes['iv'])
    if ts is None: ts = int(time.time())
    c = f"{appId}&{ts}&{data_str}&{secret}"
    d = hashlib.md5(c.encode('utf-8')).hexdigest().lower()
    return f"{appId}-{ts}-{d}", secret, idx

if __name__ == '__main__':
    si = json.load(open('signinfo.json'))
    sign, secret, idx = make_sign(si, 'documentId|56373386||fullPreview|true')
    print('aes idx', idx)
    print('secret', repr(secret))
    print('sign', sign)
