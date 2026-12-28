"""Put the sub-issues of each open epic on GitHub in build order (epic-flow starts the first Ready one). Safe to run again."""
import glob, json, re, subprocess, sys
R = '/Users/keshav/Projects/sage/context/finadvisor/epic/'
EPIC = {2: 355, 3: 361, 4: 357, 5: 358, 6: 359, 7: 354, 8: 360}
EPIC[9] = json.loads(re.search(r'^issue: (.*)$', open(glob.glob(R + 'E9-*/epic.md')[0]).read(), re.M)[1])['number']
# Since 2026-12-27 the ticket number is the build order (epic/ticket-renumber.md). Only the merged E1-T8 is worked in another epic.
MOVE = {'E1-T8': 5}
home = lambda k: MOVE.get(k, num(k)[0])
num = lambda k: tuple(map(int, re.findall(r'\d+', k)))
def gql(q, **v):
    a = ['gh', 'api', 'graphql', '-f', 'query=' + q]
    for k, x in v.items(): a += ['-F' if isinstance(x, int) else '-f', f'{k}={x}']
    return json.loads(subprocess.run(a, check=True, capture_output=True, text=True).stdout)['data']
T = {}
for f in glob.glob(R + 'E[0-9]-*/tickets/*.md'):
    s = open(f).read(); g = lambda k: json.loads(re.search(rf'^{k}: (.*)$', s, re.M)[1])
    T[g('key')] = (g('depends_on'), (g('issue') or {}).get('number'))
late = [(k, d) for k in T for d in T[k][0] if home(d) > home(k)]
assert not late, ('waits on a later epic', late)
def order(e):
    out = sorted((k for k in T if home(k) == e), key=num)
    own = [k for k in out if num(k)[0] == e]
    bad = [(k, d) for k in own for d in T[k][0] if d in own and num(d) > num(k)]
    assert not bad, ('a ticket waits on a higher number', bad)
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
