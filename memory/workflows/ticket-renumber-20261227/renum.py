"""Renumber FinAdvisor tickets: number = build order. usage: renum.py <finadvisor dir> [--apply]"""
import re,sys,os,json,glob
D=sys.argv[1] if len(sys.argv)>1 else ''; APPLY='--apply' in sys.argv
M=json.load(open(os.path.dirname(os.path.abspath(__file__))+'/map.json'))
num=lambda k:tuple(map(int,re.findall(r'\d+',k)))
odd=[]
def show(keys):
    keys=sorted(set(keys),key=num); out=[]; i=0
    while i<len(keys):
        j=i
        while j+1<len(keys) and num(keys[j+1])==(num(keys[j])[0],num(keys[j])[1]+1): j+=1
        if j-i>=2: out.append(f"{keys[i]}..T{num(keys[j])[1]}"); i=j+1
        else: out.append(keys[i]); i+=1
    return ', '.join(out)
SEP=r'(?:\.\.|/|-|, and |, | and )'
FULL=re.compile(rf'(?<![\w-])(v2-)?E(\d+)-T(\d+)(?!\d)((?:(?:{SEP}T\d+(?!\d))|/\d+(?!\d))*)')
BARE=re.compile(rf'(?<![\w.\-/`:])T(\d{{1,2}})(?![\w:])((?:{SEP}T\d+(?!\d))*)')
def conv(e,first,rest,where):
    ks=[first]
    for s,n in re.findall(rf'({SEP}|/)T?(\d+)',rest):
        n=int(n); ks+= range(ks[-1]+1,n+1) if s in('..','-') else [n]
    old=[f'E{e}-T{k}' for k in ks]
    miss=[o for o in old if o not in M]
    if miss: odd.append((where,'unmapped',miss))
    return [M.get(o,o) for o in old],old
def text(s,epic,where):
    def f(m):
        if m[1] or not 2<=int(m[2])<=8: return m[0]
        new,old=conv(int(m[2]),int(m[3]),m[4],where)
        if new==old: return m[0]
        if len(new)==1: return new[0]
        r=show(new); odd.append((where,m[0],r)); return r
    def b(m):
        new,old=conv(epic,int(m[1]),m[2],where)
        if any(o not in M for o in old) or new==old:
            odd.append((where,'bare kept',m.string[max(0,m.start()-30):m.end()+15])); return m[0]
        r=show(new); odd.append((where,'bare '+m.string[max(0,m.start()-30):m.end()],r)); return r
    s=re.sub(r'E2-T7 \(#377\)','ticket #377 (old E2-T7)',s)
    s=s.replace('E2-T1, T2, T4, T5, T7, T8)','E2-T1, T2, T4, T5, T8 and the removed #377)')
    s=re.sub(r'(?<![\w-])E2-T7 \(local','Ticket #377 (local',s)
    s=s.replace('ticket #377 (old E2-T7)','the ticket #377')
    out='';pos=0
    for m in FULL.finditer(s):
        seg=s[pos:m.start()]
        out+=(BARE.sub(b,seg) if epic else seg)+f(m); pos=m.end()
    seg=s[pos:]
    return out+(BARE.sub(b,seg) if epic else seg)
def main():
    rd=lambda f:open(f,encoding='utf-8').read()
    files=[f for p in ('epic/E[2-8]-*/**/*.md','epic/E[01]-*/**/*.md','epic/*.md','arch/**/*.md','state.md') for f in glob.glob(os.path.join(D,p),recursive=True)]
    files=[f for f in files if 'ticket-renumber' not in f]
    dirs={int(os.path.basename(d)[1]):os.path.basename(d) for d in glob.glob(D+'/epic/E[0-8]-*')}
    ren={}
    for f in files:
        m=re.search(r'/epic/(E(\d)-[^/]+)/tickets/(E\d-T\d+)(-.*)$',f)
        if m and m[3] in M and M[m[3]]!=m[3]:
            n=M[m[3]]; ren[f]=f"{D}/epic/{dirs[num(n)[0]]}/tickets/{n}{m[4]}"
    pathmap={os.path.relpath(a,D+'/epic'):os.path.relpath(b,D+'/epic') for a,b in ren.items()}
    res={}
    for f in files:
        s=orig=rd(f); m=re.search(r'/epic/E(\d)-',f); e=int(m[1]) if m and int(m[1])>1 else None
        w=os.path.relpath(f,D)
        for a,b in pathmap.items():
            if os.path.dirname(a)!=os.path.dirname(b): s=s.replace(a,os.path.dirname(b)+'/'+os.path.basename(a))
        t=text(s,e,w)
        if f in ren: t=re.sub(r'(?m)^epic: "E\d"',f'epic: "E{num(os.path.basename(ren[f]))[0]}"',t,count=1)
        res[f]=t if t!=orig else None
    for x in odd: print(*x,sep=' | ')
    print(len(ren),'renames',sum(t is not None for t in res.values()),'files change')
    if APPLY:
        body={f:(t if t is not None else rd(f)) for f,t in res.items() if t is not None or f in ren}
        for a in ren: os.remove(a)
        for f,t in body.items(): open(ren.get(f,f),'w',encoding='utf-8').write(t)

if __name__=='__main__': main()
