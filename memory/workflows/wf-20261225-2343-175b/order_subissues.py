"""Put the sub-issues of each open epic on GitHub in build order (epic-flow starts the first Ready one). Safe to run again."""
import glob, json, re, subprocess, sys
R = '/Users/keshav/Projects/sage/context/finadvisor/epic/'
EPIC = {2: 355, 3: 361, 4: 357, 5: 358, 6: 359, 7: 354, 8: 360}
E2 = [9, 10, 1, 2, 3, 11, 12, 13, 4, 5, 6, 14, 8]  # decision-v3.2 section 6
# Tickets that wait on a later epic (or that an earlier epic needs) are worked in another epic's queue. The key does not change.
MOVE = {'E1-T8': 5, 'E4-T10': 7, 'E4-T12': 7, 'E5-T11': 7, 'E8-T8': 7, 'E7-T20': 8, 'E7-T22': 8}
home = lambda k: MOVE.get(k, num(k)[0])
num = lambda k: tuple(map(int, re.findall(r'\d+', k)))
def gql(q, **v):
    a = ['gh', 'api', 'graphql', '-f', 'query=' + q]
    for k, x in v.items(): a += ['-F' if isinstance(x, int) else '-f', f'{k}={x}']
    return json.loads(subprocess.run(a, check=True, capture_output=True, text=True).stdout)['data']
T = {}
for f in glob.glob(R + 'E[0-8]-*/tickets/*.md'):
    s = open(f).read(); g = lambda k: json.loads(re.search(rf'^{k}: (.*)$', s, re.M)[1])
    T[g('key')] = (g('depends_on'), (g('issue') or {}).get('number'))
late = [(k, d) for k in T for d in T[k][0] if home(d) > home(k)]
assert not late, ('waits on a later epic', late)
def order(e):
    left, out = [k for k in T if home(k) == e], []
    if e == 2: return sorted(left, key=lambda k: E2.index(num(k)[1]))
    while left:
        k = min((k for k in left if not any(d in left for d in T[k][0])), key=num)
        out.append(k); left.remove(k)
    return out
WRITE = '--write' in sys.argv
Q = 'query($n:Int!){repository(owner:"Keshav0375",name:"FinAdvisor"){issue(number:$n){id parent{number} subIssues(first:100){nodes{id number state}}}}}'
issue_of = lambda n: gql(Q, n=n)['repository']['issue']
for k, e in MOVE.items():
    if not T[k][1]: print(k, 'has no issue yet'); continue
    s = issue_of(T[k][1])
    if (s['parent'] or {}).get('number') == EPIC[e]: continue
    print(k, T[k][1], 'parent', s['parent'], '->', EPIC[e])
    if WRITE: gql('mutation($e:ID!,$s:ID!){addSubIssue(input:{issueId:$e,subIssueId:$s,replaceParent:true}){issue{number}}}', e=issue_of(EPIC[e])['id'], s=s['id'])
for e, issue in EPIC.items():
    i = issue_of(issue)
    live = {s['number']: s for s in i['subIssues']['nodes']}
    want = [T[k][1] for k in order(e) if T[k][1]]
    miss = [n for n in want if n not in live]; assert not miss or not WRITE, (e, 'not a sub-issue', miss)
    want += [n for n in live if n not in want]
    have = list(live); print(e, 'order', want, '' if have != want else '(already)')
    if have == want or not WRITE: continue
    prev = None
    for n in want:
        if prev is None:
            if have[0] != n:
                gql('mutation($i:ID!,$s:ID!,$b:ID!){reprioritizeSubIssue(input:{issueId:$i,subIssueId:$s,beforeId:$b}){issue{number}}}', i=i['id'], s=live[n]['id'], b=live[have[0]]['id'])
        else:
            gql('mutation($i:ID!,$s:ID!,$a:ID!){reprioritizeSubIssue(input:{issueId:$i,subIssueId:$s,afterId:$a}){issue{number}}}', i=i['id'], s=live[n]['id'], a=live[prev]['id'])
        prev = n
