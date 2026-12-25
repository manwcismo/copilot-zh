
# -*- coding: utf-8 -*-
"""导出模板字符串静态片段中的 UI 文案候选（带绝对偏移）"""
import json, os, re, collections
BASE = os.path.dirname(os.path.abspath(__file__))
assets = os.path.join(BASE,'assets')
BT = chr(96); DOLLAR = '$'+'{'
KW = set('return typeof instanceof in of new delete void do else case yield await'.split())
CJK = re.compile('[\u4e00-\u9fff]')
SKIP = re.compile(r'vendor-|UniverWorkbookCanvas|gemoji|katex|shiki|-elk|\.worker|wasm|syntax\.', re.I)
ENUM = set('light dark system default primary secondary ghost outline none auto left right top bottom center start end row column button link small large medium'.split())

def tokenize(src):
    i=0;n=len(src);out=[];last=''
    while i<n:
        c=src[i]
        if c=='/' and i+1<n and src[i+1]=='/':
            j=src.find('\n',i);i=n if j<0 else j;continue
        if c=='/' and i+1<n and src[i+1]=='*':
            j=src.find('*/',i+2);i=n if j<0 else j+2;continue
        if c in ('"',"'",BT):
            q=c;j=i+1
            while j<n:
                if src[j]=='\\': j+=2;continue
                if src[j]==q: break
                j+=1
            out.append(('tmpl' if q==BT else 'str',i,j+1,src[i+1:j]));last='STR';i=j+1;continue
        if c=='/':
            if last in KW or last=='' or last in '(,=:[!&|?{};+-*%<>~^':
                j=i+1;ok=False;incls=False
                while j<n:
                    ch=src[j]
                    if ch=='\\': j+=2;continue
                    if ch=='\n': break
                    if ch=='[': incls=True
                    elif ch==']': incls=False
                    elif ch=='/' and not incls: ok=True;j+=1;break
                    j+=1
                if ok:
                    while j<n and src[j].isalpha(): j+=1
                    out.append(('regex',i,j,''));last='RE';i=j;continue
            last='/';i+=1;continue
        if c.isalnum() or c in '_$':
            j=i
            while j<n and (src[j].isalnum() or src[j] in '_$'): j+=1
            last=src[i:j];i=j;continue
        if c.isspace(): i+=1;continue
        last=c;i+=1
    return out

def split_body(body):
    segs=[];i=0;start=0;n=len(body)
    while i<n:
        ch=body[i]
        if ch=='\\': i+=2;continue
        if body.startswith(DOLLAR,i):
            if start<i: segs.append(('lit',start,i))
            depth=1;j=i+2
            while j<n and depth>0:
                c2=body[j]
                if c2=='\\': j+=2;continue
                if c2 in ('"',"'",BT):
                    q=c2;j+=1
                    while j<n:
                        if body[j]=='\\': j+=2;continue
                        if body[j]==q: j+=1;break
                        j+=1
                    continue
                if c2=='{': depth+=1
                elif c2=='}': depth-=1
                j+=1
            segs.append(('expr',i,j));i=j;start=j;continue
        i+=1
    if start<n: segs.append(('lit',start,n))
    return segs

def ok_seg(s):
    if not s or len(s)>80: return False
    if CJK.search(s): return False
    if '\\' in s: return False
    if any(ch in s for ch in '()[]{}<>|@#$%^*~="' + chr(96) + '/'): return False
    if not re.search('[A-Za-z]{2}', s): return False
    words = s.split()
    if not words: return False
    if len(words)==1:
        w=words[0]
        if not (w[0].isupper() and len(w)>=4 and w.isalpha()): return False
        if w.lower() in ENUM: return False
    else:
        if all(w[:1].islower() for w in words):
            if any('-' in w for w in words): return False
            if not any(len(w)>=4 for w in words): return False
    if re.search(r'\b[a-z]+-[a-z]+\b', s): return False
    return True

cnt = collections.Counter(); occ = []
for name in sorted(os.listdir(assets)):
    if not name.lower().endswith('.js') or SKIP.search(name): continue
    p=os.path.join(assets,name)
    src=open(p,encoding='utf-8',errors='surrogateescape').read()
    if 'scopeName' in src: continue
    for kind,a,b,body in tokenize(src):
        if kind!='tmpl' or DOLLAR not in body: continue
        base_off = a+1
        for k,s,e in split_body(body):
            if k!='lit': continue
            seg = body[s:e]
            if not ok_seg(seg): continue
            cnt[seg]+=1
            occ.append({'file':name,'start':base_off+s,'end':base_off+e,'seg':seg})
print('片段候选:', len(cnt), '出现:', len(occ))
json.dump({'counts':cnt.most_common(),'occ':occ}, open(os.path.join(BASE,'tmpl_segs.json'),'w'), ensure_ascii=False)
for s,c in cnt.most_common(60): print(c, repr(s))
