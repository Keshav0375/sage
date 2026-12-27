"""Hand edits after renum.py: epic lists, counts, plan prose, state, map file."""
import re,sys,json,glob,os
D=sys.argv[1]; H=os.path.dirname(os.path.abspath(__file__)); M=json.load(open(H+'/map.json'))
num=lambda k:tuple(map(int,re.findall(r'\d+',k)))
rd=lambda f:open(f,encoding='utf-8').read()
def wr(f,s): open(f,'w',encoding='utf-8').write(s)
def sub(f,a,b):
    s=rd(f); assert s.count(a)==1,(f,a,s.count(a)); wr(f,s.replace(a,b))
ep={int(re.search(r'/E(\d)-',f)[1]):f for f in glob.glob(D+'/epic/E[2-8]-*/epic.md')}
B=re.compile(r'(?m)^- (E\d-T\d+)\b.*\n')
bul={}; 
for e,f in ep.items():
    if e==5: continue
    s=rd(f); a=s.index('## Scope'); b=s.index('Out of scope',a)
    for m in B.finditer(s[a:b]): bul[m[1]]=m[0]
bul['E7-T14']='- E7-T14 release gate, `eval-run` workflow and the deterministic CI gate (the eval harness itself is E5)\n'
PRODKEYS={'E4-T11','E7-T19','E7-T20','E7-T21','E7-T22','E7-T23','E7-T24','E8-T8','E8-T9','E8-T10'}
for e,f in ep.items():
    if e==5: continue
    s=rd(f); a=s.index('## Scope'); b=s.index('Out of scope',a); sec=s[a:b]
    ks=sorted((k for k in bul if num(k)[0]==e),key=num)
    m0=B.search(sec); head=sec[:m0.start()]
    demo=[k for k in ks if k not in PRODKEYS]; prod=[k for k in ks if k in PRODKEYS]
    if e==7: new=head+''.join(bul[k] for k in demo)+'\nProd profile (after the phase 1 to 4 gates; the demo works without them):\n'+''.join(bul[k] for k in prod)+'\n'
    else: new=head+''.join(bul[k] for k in demo+prod)+'\n'
    wr(f,s[:a]+new+s[b:])
R=D+'/epic/README.md'; P=D+'/epic/plan.md'
n={e:len(glob.glob(f'{D}/epic/E{e}-*/tickets/*.md')) for e in range(9)}
s=rd(R)
for e,c in n.items(): s,k=re.subn(rf'(?m)^(\| E{e} \| [^|]+\| [^|]+\| )\d+( \|)',rf'\g<1>{c}\2',s); assert k==1,e
s=s.replace('renumbered 2026-12-20 from the planning ids E14..E21.','renumbered 2026-12-20 from the planning ids E14..E21.\nTicket numbers in E2 to E8 are the build order since 2026-12-27: work T1 first, then T2, and so on. No open ticket depends on a later number or a later epic. Old numbers: [ticket-renumber.md](ticket-renumber.md). A new ticket gets the number of its place in the build order, not the next free number.')
wr(R,s)
s=rd(P)
s,k=re.subn(r'Build order: E2-T1\.\.T13\. ','Build order in every epic: ticket number order (T1, T2, ...). ',s); assert k==1
wr(P,s)
f=ep[5]; s=rd(f); s=s.replace('13 tickets, E5-T1..T12, E7-T14.','12 tickets, E5-T1..T12. The release gate and `eval-run` workflow (E7-T14) are built in E7, because they need `env-up`.'); wr(f,s)
rows=''
for o in sorted(M,key=num):
    if M[o]!=o:
        t=glob.glob(f'{D}/epic/E*/tickets/{M[o]}-*.md'); assert len(t)==1,(o,t)
        x=rd(t[0]); i=re.search(r'"number":(\d+)',x)
        rows+=f"| {o} | {M[o]} | {'#'+i[1] if i else 'none yet'} | {json.loads(re.search(r'(?m)^title: (.*)$',x)[1])} |\n"
wr(D+'/epic/ticket-renumber.md',f"""# Ticket numbers, old to new (2026-12-27)

In E2 to E8 the ticket number is now the build order. Before, a new ticket got the next free number, so E2 started with T9.
E0 and E1 keep their numbers, because their pull requests are merged. Tickets that are not in the table keep their number.
Files written before this date use the old numbers: `library/research/`, `memory/workflows/` and FinAdvisor commits and code comments.
Old E2-T7 (#377, the local Ollama route) was removed on 2026-12-25; E2-T7 is now the rerank ticket.
Six tickets changed epic, because they need work from the later epic: old E4-T10, E4-T12, E5-T11 and E8-T8 are in E7; old E7-T20 and E7-T22 are in E8.

| Old | New | Issue | Title |
|---|---|---|---|
{rows}""")
f=D+'/state.md'; s=rd(f)
s=s.replace('- NEXT: E2','- 2026-12-27: tickets of E2 to E8 renumbered; number = build order. Map: epic/ticket-renumber.md. This file uses the new numbers.\n- NEXT: E2',1); wr(f,s)
print(n,sum(n.values()))
sub(ep[7],'(E7-T20 to E8-T10)','(E7-T19 to E7-T24, E8-T9 and E8-T10)')
s=rd(D+'/state.md'); s=s.replace('the ticket #377 is removed; E2 has 11 tickets','Ticket #377 is removed; E2 had 11 tickets'); wr(D+'/state.md',s)
