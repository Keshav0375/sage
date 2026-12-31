"""Draws big-picture.svg (diagram 1 of ../architecture-diagram.md). Run: python3 big-picture.py"""
import os
from html import escape as e
o=[]
C={'user':('#dbeafe','#1d4ed8'),'code':('#dcfce7','#15803d'),'kong':('#ffedd5','#c2410c'),'ai':('#ede9fe','#6d28d9'),'data':('#fef9c3','#a16207'),'ops':('#e5e7eb','#4b5563')}
def text(x,y,s,size=14,w=400,fill='#0f172a',a='middle'):
    o.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{w}" fill="{fill}" text-anchor="{a}">{e(s)}</text>')
def band(x,y,w,h,t,sub='',tx=16):
    o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="#ffffff" stroke="#cbd5e1" stroke-width="1.5"/>')
    s=f' <tspan font-weight="400" fill="#475569">{e(sub)}</tspan>' if sub else ''
    o.append(f'<text x="{x+tx}" y="{y+25}" font-size="16" font-weight="700" fill="#334155">{e(t)}{s}</text>')
def box(x,y,w,h,k,t,lines=(),n=None,db=False):
    f,s=C[k]
    if db:
        r=11
        o.append(f'<path d="M{x},{y+r} v{h-2*r} a{w/2},{r} 0 0 0 {w},0 v-{h-2*r} a{w/2},{r} 0 0 0 -{w},0 a{w/2},{r} 0 0 0 {w},0" fill="{f}" stroke="{s}" stroke-width="2"/>')
        o.append(f'<path d="M{x},{y+r} a{w/2},{r} 0 0 1 {w},0" fill="{f}" stroke="{s}" stroke-width="2"/>')
    else: o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="9" fill="{f}" stroke="{s}" stroke-width="2"/>')
    tot=19+18*len(lines); y0=y+(h-tot)/2+15+(5 if db else 0)
    text(x+w/2,y0,t,16,700)
    for i,l in enumerate(lines): text(x+w/2,y0+20+18*i,l,13.5)
    if n:
        o.append(f'<circle cx="{x+w/2}" cy="{y}" r="15" fill="{s}"/>'); text(x+w/2,y+5.5,str(n),16,700,'#fff')
def line(p,k='#334155',w=2,dash=False,both=False):
    m={'#1d4ed8':'b','#0f766e':'t','#c2410c':'o'}.get(k,'g')+('s' if k==B and w<4 else '')
    o.append(f'<path d="M'+' L'.join(f'{a},{b}' for a,b in p)+f'" fill="none" stroke="{k}" stroke-width="{w}" stroke-linejoin="round"'+(' stroke-dasharray="6 5"' if dash else '')+f' marker-end="url(#{m})"'+(f' marker-start="url(#{m})"' if both else '')+'/>')
def lab(x,y,s,fill='#0f172a',w=600,a='middle',bg='#ffffff'):
    n=len(s)*7.3; x0={'middle':x-n/2,'start':x}[a]
    o.append(f'<rect x="{x0-4}" y="{y-14}" width="{n+8}" height="19" fill="{bg}"/>'); text(x,y,s,13.5,w,fill,a)
W,H=2450,1370
B='#1d4ed8';T='#0f766e';O='#c2410c';G='#334155'
C['out']=('#ede9fe','#6d28d9')
def block(x,y,w,h,t,sub,k,dash=False):
    f,s=C[k]
    o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" fill="{f}" fill-opacity="0.35" stroke="{s}" stroke-width="2.5"'+(' stroke-dasharray="9 6"' if dash else '')+'/>')
    text(x+18,y+29,t,20,700,s,'start')
    if sub: text(x+18,y+48,sub,14,400,'#334155','start')
def two(x1,x2,y,q,a):
    """The question goes right (blue), the answer comes back left (teal)."""
    line([(x1,y),(x2-3,y)],B,4); line([(x2,y+45),(x1+3,y+45)],T,4)
    m=(x1+x2)/2
    if q: lab(m,y-13,q,B,700)
    if a: lab(m,y+70,a,T,700)
text(30,46,'FinAdvisor: the big picture',30,700,a='start')
text(30,74,'Read from left to right. An advisor asks a question about financial rules. The system answers with sources, or it refuses.',16.5,400,'#475569','start')
# the system border
o.append('<rect x="250" y="100" width="1820" height="1000" rx="20" fill="#f8fafc" stroke="#0f172a" stroke-width="2.5"/>')
text(270,128,'THE FINADVISOR SYSTEM',17,700,a='start'); text(505,128,'We build this. It runs on AWS, but the React app runs in the browser of the user.',15.5,400,'#334155','start')
# users
block(30,150,180,590,'USER','','user')
box(45,215,150,130,'user','Advisor',['at a wealth firm,','in a browser'])
box(45,420,150,105,'user','INPUT',['a question,','and a date to ask','about older rules'])
box(45,560,150,130,'user','OUTPUT',['an answer: each','sentence has a','source and a quote,','or a clear refusal'])
# frontend
block(270,150,260,590,'FRONTEND','what the user sees','code')
box(290,215,220,150,'code','React app',['React 19, TypeScript, Vite','login, chat, sources,','history, feedback'])
box(290,455,220,100,'data','S3: app files',['HTML, JS, CSS'],db=True)
box(290,605,220,110,'ops','API contract',['OpenAPI + SSE schemas:','the only link between','frontend and backend'])
# edge
block(610,150,240,590,'EDGE','the only way in','user')
box(630,215,200,110,'user','CloudFront + WAF',['HTTPS, firewall,','size limit'])
box(630,410,200,105,'user','Public ALB',['load balancer,','allowed paths only'])
box(630,615,200,100,'user','Cognito',['login, gives','a signed token'])
# backend
block(930,150,700,590,'BACKEND','Python 3.12 + FastAPI, on ECS Fargate (containers with no servers to manage)','code')
o.append('<rect x="945" y="212" width="670" height="353" rx="12" fill="#ffffff" stroke="#15803d" stroke-width="2"/>')
text(960,235,'api service: the same 8 steps for each question, no agent loop',15.5,700,a='start')
S=[('Check the user',['token, tenant,','request limit']),('Check question',['personal data,','prompt attacks']),('Cache, embed',['budget, cached','answer, vector']),('Search',['vector + full text,','allowed docs only']),
   ('Rerank',['score 15 passages,','keep the best 6']),('Evidence gate',['too weak? refuse,','do not guess']),('Write',['the model answers','from the 6 passages']),('Verify',['check each quote','and number'])]
SX=[957+164*(n%4) for n in range(8)]; SY=[262]*4+[388]*4
for n,(t,l) in enumerate(S): box(SX[n],SY[n],146,84,'code',t,l,n+1)
for n in(0,1,2,4,5,6): line([(SX[n]+146,SY[n]+42),(SX[n+1]-2,SY[n]+42)],B,2.5)
line([(SX[3]+73,346),(SX[3]+73,359),(SX[4]+73,359),(SX[4]+73,371)],B,2.5)
box(957,492,638,58,'code','llm_gateway: the only code that calls a model',['retry, cheaper fallback model, money limit for each tenant'])
box(945,600,325,115,'code','Jobs',['run one time, then stop:','database changes, test data,','quality tests (evals)'])
box(1290,600,325,115,'code','worker service',['works after the answer:','saves events to S3, clears old cache,','scores a sample of the answers'])
# ai gateway
block(1750,150,300,260,'AI GATEWAY','private, no user can reach it','kong')
box(1770,212,260,48,'user','Internal ALB')
box(1770,292,260,100,'kong','Kong 3.9',['the only place with an','OpenAI key; limits, traces'])
line([(1900,260),(1900,289)],O,3)
# data
block(1750,440,300,610,'DATABASE + STORAGE','','data')
box(1770,485,260,105,'data','Redis (Valkey 8)',['answer cache, limits,','resume a cut answer'],db=True)
box(1770,615,260,165,'data','Postgres 17 + pgvector',['passages and vectors,','users, chats, budgets, costs','each tenant sees only','its own rows'],db=True)
box(1770,808,260,100,'data','S3: documents',['originals, parsed, rejected'],db=True)
box(1770,945,260,85,'data','Athena + Glue + dbt',['reports on documents,','quality and cost'])
line([(1900,908),(1900,942)],G,2)
# outside
block(2150,150,270,400,'OPENAI','outside: the only model provider','out',True)
for n,(t,l) in enumerate([('text-embedding-3-small',['text into vectors']),('gpt-6-luna',['rerank, and','fallback for answers']),('gpt-6.1-terra',['writes the answer'])]): box(2170,215+108*n,230,92,'out',t,l)
# main path
two(195,290,255,'','')
lab(230,238,'ask',B,700,bg='#f8fafc'); lab(230,325,'read',T,700,bg='#f8fafc')
two(510,630,245,'','')
lab(570,205,'question',B,700,bg='#f8fafc'); lab(570,226,'/v1/chat',B,400,bg='#f8fafc'); lab(558,315,'answer',T,700,bg='#f8fafc')
line([(705,325),(705,407)],B,4); line([(755,410),(755,328)],T,4)
two(830,945,440,'','')
lab(888,421,'question',B,700,bg='#f8fafc'); lab(888,510,'answer,',T,700,bg='#f8fafc'); lab(888,529,'as a stream',T,700,bg='#f8fafc')
# side calls
line([(630,312),(590,312),(590,505),(513,505)],G,2); lab(590,400,'files',bg='#f8fafc')
line([(510,350),(552,350),(552,665),(627,665)],G,2,True); lab(566,600,'log in',bg='#f8fafc')
line([(945,552),(905,552),(905,665),(833,665)],G,2,True); lab(888,690,'login keys',bg='#f8fafc')
line([(1615,236),(1767,236)],O,4); lab(1690,205,'model calls',O,700,bg='#f8fafc'); lab(1690,224,'steps 3, 5, 7',O,400,bg='#f8fafc')
line([(1615,480),(1712,480),(1712,535),(1767,535)],G,2.5); lab(1690,446,'cache, limits',bg='#f8fafc'); lab(1690,465,'steps 1, 3, 8',w=400,bg='#f8fafc')
line([(1615,545),(1668,545),(1668,650),(1767,650)],G,2.5); lab(1690,592,'search, save',bg='#f8fafc'); lab(1690,611,'steps 1, 3, 4, 8',w=400,bg='#f8fafc')
line([(1615,692),(1767,692)],G,2); lab(1690,682,'read events',bg='#f8fafc')
line([(2030,342),(2147,342)],O,4); lab(2100,312,'HTTPS',O,700,bg='#ffffff')
# documents
block(30,790,180,260,'SOURCES','outside, public','out',True)
box(45,850,150,170,'out','Rules and funds',['eCFR (US)','EUR-Lex (EU)','legislation.gov.uk','SEC fund papers'])
block(270,790,1360,260,'DOCUMENT PIPELINE','a job that fills the database before the questions come','code')
D=[('A. Fetch and parse',['only new and','changed documents']),('B. Scan',['prompt attacks? move it','to the rejected files']),('C. Hide and split',['hide personal data,','cut into passages']),('D. Embed',['each new passage','into a vector']),('E. Publish',['all in one step: old','or new, never a mix'])]
dx=[290+266*n for n in range(5)]
for n,(t,l) in enumerate(D):
    box(dx[n],858,220,88,'code',t,l)
    if n: line([(dx[n]-46,902),(dx[n]-3,902)],G,3)
line([(195,902),(287,902)],G,3); lab(230,885,'read',bg='#f8fafc')
line([(dx[4]+220,885),(1690,885),(1690,738),(1767,738)],G,3); lab(1690,790,'passages',bg='#f8fafc'); lab(1690,809,'+ vectors',bg='#f8fafc')
line([(400,946),(400,1030),(1728,1030),(1728,865),(1767,865)],G,2); lab(620,1034,'original and parsed files',bg='#eefbf2')
box(dx[3],972,220,42,'kong','Kong (own copy)')
line([(dx[3]+110,946),(dx[3]+110,969)],O,3)
line([(dx[3]+220,993),(1650,993),(1650,1075),(2110,1075),(2110,500),(2147,500)],O,3); lab(1880,1080,'passages to embed',O,700,bg='#f8fafc')
# build and run
block(30,1150,1500,180,'BUILD AND DEPLOY','everything is code, no manual changes in AWS','ops')
P=[('Terraform',['creates all AWS parts']),('GitHub Actions',['tests each change,','builds, deploys']),('ECR',['Docker images:','fa-api, fa-kong']),('ECS Fargate',['runs api, worker,','Kong and the jobs']),('Rollback',['back to the last','good image']),('SSM',['keeps the secrets'])]
px=[50+247*n for n in range(6)]
for n,(t,l) in enumerate(P): box(px[n],1218,212,88,'ops',t,l)
for n in(2,3,4): line([(px[n]-35,1262),(px[n]-3,1262)],G,2.5)
line([(700,1150),(700,1103)],G,3); lab(716,1131,'deploys the system',a='start')
block(1570,1150,850,180,'WATCH','what happened, how fast, how much','ops')
box(1590,1218,240,88,'ops','CloudWatch',['logs, metrics, alarms'])
box(1850,1218,240,88,'ops','X-Ray',['time of each step'])
box(2110,1218,290,88,'out','Langfuse (outside)',['model calls: tokens, cost,','quality scores'])
line([(1750,1100),(1750,1147)],G,3,True); lab(1766,1131,'logs, traces, cost',a='start')
# legend
o.append('<rect x="2150" y="600" width="270" height="450" rx="14" fill="#ffffff" stroke="#cbd5e1" stroke-width="1.5"/>')
text(2170,630,'How to read it',17,700,a='start')
for n,(k,w,d,t) in enumerate([(B,4,False,'question (in)'),(T,4,False,'answer (out)'),(O,4,False,'model call'),(G,2.5,False,'data'),(G,2.5,True,'login, or logs')]):
    y=660+33*n; line([(2170,y),(2230,y)],k,w,d); text(2246,y+5,t,15,a='start')
for n,(k,t) in enumerate([('user','user, edge, network'),('code','our code'),('kong','AI gateway (Kong)'),('data','database, storage, reports'),('ops','build, run, watch, contract'),('out','outside, not ours')]):
    y=822+35*n; f,s=C[k]; o.append(f'<rect x="2170" y="{y}" width="40" height="23" rx="5" fill="{f}" stroke="{s}" stroke-width="2"/>'); text(2222,y+17,t,15,a='start')
def mk(i,c): return f'<marker id="{i}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="11" markerHeight="11" markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{c}"/></marker>'
def mkb(i,c): return mk(i,c).replace('="11"','="17"').replace('refX="8"','refX="7"')
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'big-picture.svg'), 'w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Helvetica, Arial, sans-serif" role="img" aria-label="FinAdvisor big picture, left to right: user, React frontend, edge, FastAPI backend, Kong AI gateway, OpenAI, databases and storage, with the document pipeline, delivery and monitoring below"><defs>{mk("g","#334155")}{mkb("b",B)}{mkb("t",T)}{mk("o",O)}{mk("bs",B)}</defs><rect width="{W}" height="{H}" fill="#ffffff"/>\n'+'\n'.join(o)+'\n</svg>\n')
