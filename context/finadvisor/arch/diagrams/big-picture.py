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
    m={'#1d4ed8':'b','#b91c1c':'r'}.get(k,'g')
    o.append(f'<path d="M'+' L'.join(f'{a},{b}' for a,b in p)+f'" fill="none" stroke="{k}" stroke-width="{w}" stroke-linejoin="round"'+(' stroke-dasharray="6 5"' if dash else '')+f' marker-end="url(#{m})"'+(f' marker-start="url(#{m})"' if both else '')+'/>')
def lab(x,y,s,fill='#0f172a',w=600,a='middle',bg='#ffffff'):
    n=len(s)*7.3; x0={'middle':x-n/2,'start':x}[a]
    o.append(f'<rect x="{x0-4}" y="{y-14}" width="{n+8}" height="19" fill="{bg}"/>'); text(x,y,s,13.5,w,fill,a)
W,H=1800,1250
B='#1d4ed8';R='#b91c1c'
text(40,42,'FinAdvisor: from the question to the response',26,700,a='start')
text(40,66,'Thick blue: the main path. Thin: data and model calls. Dotted: side paths. Follow the numbers 1 to 8.',14.5,400,'#475569','start')
# images
band(890,56,890,104,'Docker images')
I=[('Build once',['fa-api and fa-kong']),('ECR',['keeps each version']),('ECS Fargate',['runs api, worker, Kong']),('Rollback',['to the last good image'])]
for i,(t,l) in enumerate(I):
    box(1030+186*i,76,166,64,'ops',t,l)
    if i: line([(1030+186*i-20,108),(1030+186*i-3,108)])
# edge
band(270,86,560,170,'Edge','checks before our code')
box(40,120,190,100,'user','User',['advisor in the browser','(React SPA)'])
box(330,120,200,100,'user','CloudFront + WAF',['HTTPS, firewall,','size limit'])
box(620,120,190,100,'user','Public ALB',['load balancer,','allowed paths only'])
for a,b in((230,330),(530,620)):
    line([(a,150),(b-3,150)],B,4); line([(b,192),(a+3,192)],B,4)
lab(280,141,'question',B,700); 
# api
band(20,310,1760,260,'api (FastAPI)','one fixed sequence for each question, no agent loop',140)
X=[40+218*i for i in range(8)]; w=192; y=375;h=125
S=[('Check the user',['clean headers, token,','tenant, role,','request limit']),('Check the question',['hide personal data,','find prompt injection,','find the as-of date']),('Cache and embed',['reserve tenant budget,','same question before?','question into a vector']),('Hybrid search',['vector + full text,','only permitted documents,','best 30 passages']),('Rerank',['score the first 15,','keep the best 6']),('Evidence gate',['are the passages','strong enough','to answer?']),('Write the answer',['llm_gateway: retry,','fallback to luna;','each claim has a quote']),('Verify each sentence',['source, quote, numbers,','personal data;','drop what fails'])]
line([(715,220),(715,284),(136,284),(136,357)],B,4)
for i,(t,l) in enumerate(S): box(X[i],y,w,h,'code',t,l,i+1)
for i in range(7): line([(X[i]+w,437),(X[i+1]-3,437)],B,4)
lab(X[6]-14,424,'yes',B,700)
c=[x+w/2 for x in X]
line([(c[7],357),(c[7],192),(813,192)],B,4)
line([(c[5],357),(c[5],196)],R,2.5)
lab(c[5]+8,304,'no: clear refusal',R,700,'start','#ffffff')
lab(1450,180,'response: cited answer, sentence by sentence (SSE)',B,700,bg='#ffffff')
lab(280,212,'response',B,700)
# lower
box(40,680,192,100,'user','Cognito',['login and','login keys'])
line([(136,500),(136,677)],dash=True); lab(136,622,'verify token',bg='#ffffff')
line([(40,195),(10,195),(10,730),(37,730)],dash=True)
box(490,680,340,170,'data','Postgres 17 + pgvector',['passages, vectors, full text','chats, events','cost of each model call (llm_ledger)','row-level security for each tenant'],db=True)
box(262,680,200,170,'data','Redis',['answer cache','limits: user, tenant','resume a cut stream','(fast, shared by all','copies of the api)'],db=True)
line([(200,503),(200,540),(310,540),(310,677)],both=True); lab(310,622,'user limit',bg='#ffffff')
line([(c[2]-50,503),(c[2]-50,540),(410,540),(410,677)],both=True); lab(410,622,'cache',bg='#ffffff')
line([(c[3],503),(c[3],677)],both=True); lab(c[3],622,'search',bg='#ffffff')
box(930,680,630,95,'kong','Kong: AI gateway, model routes /llm only',['private service, plugins: key-auth, rate-limiting, ai-proxy, langfuse-tracer','the only place with the OpenAI key'])
box(930,590,630,50,'user','Internal ALB: private, model calls only')
for x in(c[2]+45+343,c[4]+45,c[6]): line([(x,640),(x,677)],B,4 if x==c[6] else 2)
line([(c[2]+45,500),(c[2]+45,540),(960,540),(960,587)]); lab(960,565,'embed',bg='#ffffff')
line([(c[4]+45,500),(c[4]+45,587)]); lab(c[4]+45,565,'rerank',bg='#ffffff')
line([(c[6],503),(c[6],587)],B,4,both=True); lab(c[6],565,'answer (stream)',B,700,bg='#ffffff')
o.append('<rect x="930" y="850" width="630" height="120" rx="12" fill="#f5f3ff" stroke="#6d28d9" stroke-width="1.5"/>'); text(1245,872,'OpenAI',16,700)
box(945,886,205,68,'ai','embed',['text-embedding-3-small']); box(1160,886,180,68,'ai','rerank',['gpt-6-luna']); box(1350,886,195,68,'ai','answer',['gpt-6.1-terra'])
line([(1047,775),(1047,847)]); line([(1250,775),(1250,847)]); line([(1447,775),(1447,847)],B,4,both=True)
box(1625,680,155,95,'ops','Langfuse',['traces, tokens,','cost, scores'])
line([(1560,727),(1622,727)],dash=True)
line([(c[7]+20,500),(c[7]+20,677)],dash=True); lab(c[7]+20,622,'traces',bg='#ffffff')
# docs
band(20,1030,1540,195,'Document pipeline','runs before the questions',335)
yy=1085;hh=90
box(40,yy,190,hh,'ops','Public sources',['eCFR, SEC, EUR-Lex,','legislation.gov.uk'])
D=[('Fetch, parse',['new and','changed']),('Scan',['injection,','personal data']),('Chunk',['hide personal','data, split']),('Embed',['new chunks','only']),('Publish',['one','transaction'])]
dx=[285+122*i for i in range(5)]
line([(230,yy+45),(dx[0]-3,yy+45)])
for i,(t,l) in enumerate(D): box(dx[i],yy,104,hh,'code',t,l)
for i in range(4): line([(dx[i]+104,yy+45),(dx[i+1]-3,yy+45)])
box(262,875,150,100,'data','S3',['original files,','parsed sections'],db=True)
line([(337,yy),(337,978)])
line([(800,yy),(800,853)],w=3); lab(800,1005,'passages and vectors',bg='#ffffff')
box(960,yy,190,hh,'kong','Kong sidecar',['same /llm routes'])
line([(dx[3]+52,yy+hh),(dx[3]+52,1200),(1055,1200),(1055,yy+hh+3)])
line([(1055,yy),(1055,957)]); 
box(1210,yy,330,hh,'ops','Bad document?',['The scan moves it to quarantine.','It never gets into the index.'])
def mk(i,c): return f'<marker id="{i}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="11" markerHeight="11" markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{c}"/></marker>'
def mkb(i,c): return mk(i,c).replace('="11"','="17"').replace('refX="8"','refX="7"')
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'big-picture.svg'), 'w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Helvetica, Arial, sans-serif" role="img" aria-label="FinAdvisor big picture: Docker images, user, edge, api steps 1 to 8, Postgres, internal load balancer, Kong, OpenAI, Langfuse and the document pipeline"><defs>{mk("g","#334155")}{mkb("b",B)}{mk("r",R)}</defs><rect width="{W}" height="{H}" fill="#ffffff"/>\n'+'\n'.join(o)+'\n</svg>\n')
