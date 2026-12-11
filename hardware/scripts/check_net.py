import re,sys
sys.path.insert(0,'/home/claude/wearable/tools')
from design import PARTS
t=open(sys.argv[1]).read()
nets={}
for m in re.finditer(r'\(net \(code "?\d+"?\) \(name "([^"]*)"\)(.*?)\)\s*(?=\(net |\)\s*\)\s*$)',t,re.S):
    name=m.group(1).lstrip('/')
    nodes=re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)',m.group(2))
    nets[name]=set((r,p) for r,p in nodes if not r.startswith('#'))
exp={}
for p in PARTS:
    for pin,n in p['nets'].items():
        if n: exp.setdefault(n,set()).add((p['ref'],pin))
ok=True
for n,s in exp.items():
    got=nets.get(n)
    if got!=s:
        ok=False; print('MISMATCH',n,'exp',sorted(s),'got',sorted(got) if got else None)
extra=[n for n in nets if n not in exp and nets[n] and not n.startswith('unconnected')]
print('extra nets:',[(n,sorted(nets[n])) for n in extra])
print('ALL OK' if ok else 'ERRORS', len(exp),'nets')
