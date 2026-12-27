import re,glob,os,json
T={}
for f in glob.glob('E*/tickets/*.md'):
    s=open(f).read(); g=lambda k:(re.search(rf'^{k}: (.*)$',s,re.M) or [0,''])[1]
    k=g('key').strip('"'); i=re.search(r'"number":(\d+)',g('issue'))
    T[k]=dict(f=f,dep=re.findall(r'"([^"]+)"',g('depends_on')),st=g('status'),ph=g('phase'),n=i and i[1],t=g('title'))
if __name__=='__main__':
    num=lambda k:tuple(map(int,re.findall(r'\d+',k)))
    for k in sorted(T,key=num):
        t=T[k]; bad=[d for d in t['dep'] if d in T and num(d)>num(k)]
        print(k,'#%s'%t['n'],t['st'],t['ph'],t['dep'],'BAD' if bad else '',bad or '',[d for d in t['dep'] if d not in T] or '')
