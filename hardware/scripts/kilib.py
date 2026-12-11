import re, os
SYMDIR='/usr/share/kicad/symbols'
_cache={}
def _blocks(text):
    """yield top-level (symbol ...) blocks inside kicad_symbol_lib"""
    i=text.index('(kicad_symbol_lib')+1
    n=len(text); depth=0; start=None
    j=i
    while j<n:
        c=text[j]
        if c=='"':
            j+=1
            while text[j]!='"':
                if text[j]=='\\': j+=1
                j+=1
        elif c=='(':
            depth+=1
            if depth==1: start=j
        elif c==')':
            if depth==1 and start is not None:
                yield text[start:j+1]; start=None
            depth-=1
            if depth<0: break
        j+=1
def load(lib):
    if lib not in _cache:
        t=open(os.path.join(SYMDIR,lib+'.kicad_sym')).read()
        d={}
        for b in _blocks(t):
            m=re.match(r'\(symbol "([^"]+)"',b)
            if m: d[m.group(1)]=b
        _cache[lib]=d
    return _cache[lib]
def get_symbol(lib,name):
    """return flattened symbol text named 'lib:name' (resolves extends)"""
    d=load(lib); b=d[name]
    m=re.search(r'\(extends "([^"]+)"\)',b)
    if m:
        parent=d[m.group(1)]
        # child props + parent body (sub-symbols renamed)
        props=re.findall(r'\(property .*?\n\s*\)\n',b,re.S)
        pbody=parent
        # take parent sub symbols
        subs=[]
        for sb in _sub(pbody):
            subs.append(sb.replace('(symbol "%s_'%m.group(1),'(symbol "%s_'%name,1))
        # parent flags (pin_names, in_bom etc) from parent header
        head=re.match(r'\(symbol "[^"]+"(.*?)\n\s*\(property',pbody,re.S).group(1)
        b='(symbol "%s"%s\n'%(name,head)+''.join('    '+p.strip()+'\n' for p in props)+''.join('    '+s+'\n' for s in subs)+'  )'
    b=b.replace('(symbol "%s"'%name,'(symbol "%s:%s"'%(lib,name),1)
    return b
def _sub(b):
    out=[]; i=1; n=len(b); depth=0; start=None; j=1
    while j<n:
        c=b[j]
        if c=='"':
            j+=1
            while b[j]!='"':
                if b[j]=='\\': j+=1
                j+=1
        elif c=='(':
            depth+=1
            if depth==1: start=j
        elif c==')':
            if depth==1:
                blk=b[start:j+1]
                if blk.startswith('(symbol '): out.append(blk)
            depth-=1
        j+=1
    return out
def pins(symtext):
    """list of dict(number,name,x,y,angle,length,type) for unit 0/1"""
    res=[]
    for m in re.finditer(r'\(pin (\w+) (\w+)\s*\(at ([-\d.]+) ([-\d.]+) ([-\d.]+)\)\s*\(length ([\d.]+)\).*?\(name "([^"]*)".*?\(number "([^"]*)"',symtext,re.S):
        res.append(dict(type=m.group(1),x=float(m.group(3)),y=float(m.group(4)),angle=float(m.group(5)),length=float(m.group(6)),name=m.group(7),number=m.group(8)))
    return res
