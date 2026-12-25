
# -*- coding: utf-8 -*-
"""统计带插值的模板字符串里的静态片段（UI 文案），评估是否值得补译"""
import json, os, re, collections
BASE = os.path.dirname(os.path.abspath(__file__))
assets = os.path.join(BASE, 'assets')
BT = chr(96)
DOLLAR = '$' + '{'
KW = set('return typeof instanceof in of new delete void do else case yield await'.split())

def tokenize(src):
    i=0; n=len(src); out=[]; last=''
    while i<n:
        c=src[i]
        if c=='/' and i+1<n and src[i+1]=='/':
            j=src.find('\n',i); i=n if j<0 else j; continue
        if c=='/' and i+1<n and src[i+1]=='*':
            j=src.find('*/',i+2); i=n if j<0 else j+2; continue
        if c in ('"',"'",BT):
            q=c; j=i+1
            while j<n:
                if src[j]=='\\': j+=2; continue
                if src[j]==q: break
                j+=1
            out.append(('tmpl' if q==BT else 'str', i, j+1, src[i+1:j]))
            last='STR'; i=j+1; continue
        if c=='/':
            if last in KW or last=='' or last in '(,=:[!&|?{};+-*%<>~^':
                j=i+1; ok=False; incls=False
                while j<n:
                    ch=src[j]
                    if ch=='\\': j+=2; continue
                    if ch=='\n': break
                    if ch=='[': incls=True
                    elif ch==']': incls=False
                    elif ch=='/' and not incls: ok=True; j+=1; break
                    j+=1
                if ok:
                    while j<n and src[j].isalpha(): j+=1
                    out.append(('regex',i,j,'')); last='RE'; i=j; continue
            last='/'; i+=1; continue
        if c.isalnum() or c in '_$':
            j=i
            while j<n and (src[j].isalnum() or src[j] in '_$'): j+=1
            last=src[i:j]; i=j; continue
        if c.isspace(): i+=1; continue
        last=c; i+=1
    return out

def split_body(body):
    segs=[]; i=0; start=0; n=len(body)
    while i<n:
        ch=body[i]
        if ch=='\\': i+=2; continue
        if body.startswith(DOLLAR,i):
            if start<i: segs.append(('lit', body[start:i]))
            depth=1; j=i+2
            while j<n and depth>0:
                c2=body[j]
                if c2=='\\': j+=2; continue
                if c2 in ('"',"'",BT):
                    q=c2; j+=1
                    while j<n:
                        if body[j]=='\\': j+=2; continue
                        if body[j]==q: j+=1; break
                        j+=1
                    continue
                if c2=='{': depth+=1
                elif c2=='}': depth-=1
                j+=1
            segs.append(('expr', body[i:j])); i=j; start=j; continue
        i+=1
    if start<n: segs.append(('lit', body[start:n]))
    return segs

CJK = re.compile('[\u4e00-\u9fff]')
SKIP = re.compile(r'vendor-|UniverWorkbookCanvas|gemoji|katex|shiki|-elk|\.worker|wasm|syntax\.', re.I)
def ui_seg(s):
    if not s.strip() or len(s) > 80: return False
    if CJK.search(s): return False
    if not re.search('[A-Za-z]{2}', s): return False
    if any(ch in s for ch in '\\/{}[]<>|@#$%^*~=' + chr(96)): return False
    words = s.split()
    if not words: return False
    if len(words) == 1:
        w = words[0]
        return w[0].isupper() and len(w) >= 4 and w.isalpha()
    return sum(1 for w in words if w[:1].isalpha()) == len(words)
cnt = collections.Counter()
for name in sorted(os.listdir(assets)):
    if not name.lower().endswith('.js') or SKIP.search(name): continue
    src = open(os.path.join(assets,name), encoding='utf-8', errors='surrogateescape').read()
    if 'scopeName' in src: continue
    for kind, a, b, body in tokenize(src):
        if kind != 'tmpl' or DOLLAR not in body: continue
        for k, seg in split_body(body):
            if k != 'lit': continue
            if ui_seg(seg): cnt[seg] += 1
print('静态片段候选:', len(cnt), '出现次数:', sum(cnt.values()))
for s, c in cnt.most_common(45): print(c, repr(s))
json.dump(cnt.most_common(), open(os.path.join(BASE,'tmpl_segments.json'),'w'), ensure_ascii=False, indent=0)
