"""Renumber on GitHub: titles, body text, parents, board fields. Reads issues_backup.json (taken before), so a rerun gives the same result."""
import json,re,subprocess,sys,os
sys.argv=[sys.argv[0]]+[a for a in sys.argv[1:]]; WRITE='--write' in sys.argv
H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H)
a=sys.argv; sys.argv=['x']; import renum; sys.argv=a
M=renum.M; num=renum.num; SAGE='/Users/keshav/Projects/sage/context/finadvisor/epic/'
def sh(*c,inp=None):
    r=subprocess.run(c,input=inp,capture_output=True,text=True)
    if r.returncode: sys.exit(f'{c[:4]} {r.stdout} {r.stderr}')
    return r.stdout
def gql(q,**v):
    o=json.loads(sh('gh','api','graphql','--input','-',inp=json.dumps({'query':q,'variables':v})))
    assert not o.get('errors'),o; return o['data']
I={i['number']:i for i in json.load(open(H+'/issues_backup.json'))}
B={i['content']['number']:i for i in json.load(open(H+'/board.json'))['items']}
import glob
paths={}
for f in glob.glob(H+'/copy2/epic/E[2-8]-*/tickets/*.md'):  # files before the change
    k=re.match(r'E\d-T\d+',os.path.basename(f))[0]; paths[k]=os.path.relpath(f,H+'/copy2/epic')
dirs={int(p[1]):p.split('/')[0] for p in paths.values()}
P='PVT_kwHOBTMg2M4BqpYO'; FT='PVTF_lAHOBTMg2M4BqpYOzho_k9A'
opts={f['name']:f for f in json.loads(sh('gh','project','field-list','7','--owner','Keshav0375','--format','json'))['fields']}
def opt(field,pre): return next(o['id'] for o in opts[field]['options'] if o['name'].startswith(pre))
EPIC={1:356,2:355,3:361,4:357,5:358,6:359,7:354,8:360}
def newbody(n,oldkey):
    s=I[n]['body']
    for k,p in paths.items():
        if k in M and M[k][:2]!=k[:2]: s=s.replace(p,dirs[num(M[k])[0]]+'/'+os.path.basename(p))
    e=num(oldkey)[0] if oldkey else None
    s=renum.text(s,e if e and e>1 else None,f'#{n}')
    if n in EPIC.values() and n!=356:  # ticket lists of an epic: in number order
        key=lambda l:num(re.search(r'E\d-T\d+',l)[0])
        for pat in (r'(?:^- (?:\*\*)?E\d-T\d+.*\n)+',r'(?:^- \[.\] #\d+ \[E\d-T\d+\].*(?:\n|\Z))+'):
            def srt(m):
                L=[l for l in m[0].split('\n') if l]; return '\n'.join(sorted(L,key=key))+('\n' if m[0].endswith('\n') else '')
            s=re.sub(pat,srt,s,flags=re.M)
    return s
plan=[]
for n,it in I.items():
    if n not in B: continue
    t=it['title']; m=re.match(r'\[Fin-E(\d)T(\d+)\] ',t); em=re.match(r'\[E(\d)\] ',t)
    old=f'E{m[1]}-T{int(m[2])}' if m else f'E{em[1]}' if em else None
    if n==377: plan.append((n,'[Removed] '+t[m.end():],None,None,None)); continue
    if not old or old[:2]=='E0': continue
    new=M.get(old,old); nt=t
    if m and new!=old: e,x=num(new); nt=f'[Fin-E{e}T{x:02d}] '+t[m.end():]
    b=newbody(n,old); plan.append((n,nt,b if b!=it['body'] else None,new,old))
titles=[p[1].split(']')[0] for p in plan]; assert len(titles)==len(set(titles)),'duplicate key'
for n,nt,b,new,old in plan: print(n,I[n]['title'][:16],'->',nt[:60],'body' if b else '')
left=[(n,re.findall(r'E2-T7\b.{0,30}',I[n]['body'])) for n in I if n in B and n!=377 and 'E2-T7' in I[n]['body']]; print('old E2-T7 in bodies',left)
if '--show' in sys.argv: print(next(p[2] for p in plan if p[0]==int(sys.argv[-1])))
if WRITE:
    def one(x):
        n,nt,b,new,old=x
        d={}
        if nt!=I[n]['title']: d['title']=nt
        if b: d['body']=b
        if d: sh('gh','api','-X','PATCH',f'repos/Keshav0375/FinAdvisor/issues/{n}','--input','-',inp=json.dumps(d))
        if new:
            sets=[(FT,{'text':new})]
            e=num(new)[0]
            if old in M and num(old)[0]!=e:
                lane=['L-FOUND','L-RAG','L-GATEWAY','L-UI','L-DATA','L-EVAL','L-SAFE','L-INFRA','L-OBS'][e]
                sets+=[(opts['Epic']['id'],{'singleSelectOptionId':opt('Epic',f'E{e} ')}),(opts['Lane']['id'],{'singleSelectOptionId':opt('Lane',lane)})]
            for f,v in sets:
                gql('mutation($p:ID!,$i:ID!,$f:ID!,$v:ProjectV2FieldValue!){updateProjectV2ItemFieldValue(input:{projectId:$p,itemId:$i,fieldId:$f,value:$v}){projectV2Item{id}}}',p=P,i=B[n]['id'],f=f,v=v)
    from concurrent.futures import ThreadPoolExecutor
    list(ThreadPoolExecutor(3).map(one,plan))
    print('written')
