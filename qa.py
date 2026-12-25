
# -*- coding: utf-8 -*-
import json, os, re, collections
BASE = os.path.dirname(os.path.abspath(__file__))
DOLLAR = '$' + '{'
trans = json.load(open(os.path.join(BASE,'trans.json'), encoding='utf-8'))
part = json.load(open(os.path.join(BASE,'trans_partial.json'), encoding='utf-8'))
print('base entries:', len(trans), 'partial:', len(part))
nl = [k for k,v in trans.items() if '\n' in v or '\r' in v]
print('含换行:', len(nl), nl[:5])
bad = [k for k,v in trans.items() if DOLLAR in v]
print('含模板占坑:', len(bad), bad[:5])
longr = sorted(((len(v)/max(len(k),1), k, v) for k,v in trans.items() if len(k)>6), reverse=True)[:8]
print('最长膨胀比:')
for r,k,v in longr: print('  %.2f %r -> %r' % (r,k,v))
allow = re.compile(r'\b(GitHub|Copilot|MCP|API|URL|JSON|YAML|HTTP|SSH|PR|SDK|CLI|TypeScript|JavaScript|Python|Rust|Markdown|Azure|DevOps|Slack|Notion|Jira|Linear|Figma|Code|GUI|CPU|GPU|npm|pnpm|git|commit|diff|token|email|id|OK|OAuth|WebSocket|SQL|HTML|CSS|SVG|PNG|PDF|IPC|UI|UX|WSL|TODO|FIXME|LLM|AI|GPT|Docker|Kubernetes|Postgres|Supabase|Stripe|Sentry)\b')
cands = []
for k,v in trans.items():
    if v == k: continue
    left = allow.sub('', v)
    words = re.findall(r'[A-Za-z]{5,}', left)
    if words: cands.append((k, v, words[:4]))
print('译文仍含较长英文词:', len(cands))
for k,v,w in cands[:25]: print('  %r -> %r %s' % (k, v, w))
