import re,os,json
os.chdir('/Users/keshav/Projects/sage/context/finadvisor/epic')
import sys; sys.path.insert(0,'/private/tmp/claude-501/s/759823295922/scratchpad')
from order import T
num=lambda k:tuple(map(int,re.findall(r'\d+',k)))
E2=[9,10,1,2,3,11,12,13,4,5,6,14,8]
MOVE={'E4-T10':7,'E4-T12':7,'E5-T11':7,'E8-T8':7,'E7-T20':8,'E7-T22':8}
home=lambda k:MOVE.get(k,num(k)[0])
PH={'E5-T11':3,'E7-T12':3,'E7-T14':3,'E4-T10':4,'E7-T13':4}  # plan.md section 2; only E7 mixes phases
PH.update({k:5 for k in ['E4-T12','E4-T13','E8-T9']+[f'E7-T{i}' for i in range(16,23)]})
rank=lambda k:(PH.get(k,1),num(k))
M={}
for e in range(2,9):
    left=[k for k in T if home(k)==e]; out=[]
    if e==2: out=sorted(left,key=lambda k:E2.index(num(k)[1]))
    else:
        while left:
            k=min((k for k in left if not any(d in left for d in T[k]['dep'])),key=rank); out.append(k); left.remove(k)
    for i,k in enumerate(out,1): M[k]=f'E{e}-T{i}'
if __name__=='__main__':
    for k,v in M.items(): print(k,'->',v,'' if k==v else '*',T[k]['t'][:60])
    print('changed',sum(k!=v for k,v in M.items()),len(M))
    n=lambda k:num(M.get(k,k))
    print('bad',[(M.get(k,k),M.get(d,d)) for k in M for d in T[k]['dep'] if n(d)>n(k)])
    json.dump(M,open('/private/tmp/claude-501/s/759823295922/scratchpad/map.json','w'))
