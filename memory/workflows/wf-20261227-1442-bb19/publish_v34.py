"""Publish v3.4 epics and tickets to GitHub issues and board 7. Dry run by default; --write to change GitHub. Safe to run again."""
import importlib.util, json, os, re, subprocess, sys, tempfile, time
from collections import Counter
W = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(W + '/../../..')
sp = importlib.util.spec_from_file_location('old', W + '/../wf-20261225-2310-87fa/publish_v31.py'); P = importlib.util.module_from_spec(sp); sp.loader.exec_module(P)
WRITE = '--write' in sys.argv; OLD = '1d753c1'; REPO = 'Keshav0375/FinAdvisor'; PID = 'PVT_kwHOBTMg2M4BqpYO'
EPIC = {2: 355, 3: 361, 4: 357, 5: 358, 6: 359, 7: 354, 8: 360}  # 9 comes from E9/epic.md
LANE = dict(zip('E0 E1 E2 E3 E4 E5 E6 E7 E8 E9'.split(), 'L-FOUND L-RAG L-GATEWAY L-UI L-DATA L-EVAL L-SAFE L-INFRA L-OBS L-DEMO'.split()))
before = {i['number']: i for i in json.load(open(W + '/publish-backup/issues.json'))}
def gql(q, **v):
    for wait in (30, 90, 300, 0):
        r = subprocess.run(['gh', 'api', 'graphql', '--input', '-'], input=json.dumps({'query': q, 'variables': v}), capture_output=True, text=True)
        if r.returncode == 0 and '"errors"' not in r.stdout: return json.loads(r.stdout)['data']
        msg = r.stdout + r.stderr
        if not wait or not re.search('(?i)secondary|rate limit|submitted too|502|503|timeout', msg): raise SystemExit(msg[:600])
        time.sleep(wait)
def files():
    P.tree.cache_clear()
    return {(m := P.parse(P.read(None, f))[0])['key']: (f, m) for f in P.tree(None)}
def phases():
    out = {}
    e = None
    for l in open(ROOT + '/context/finadvisor/epic/plan.md'):
        c = [x.strip() for x in l.split('|')]
        if len(c) == 6 and (m := re.match(r'(\d) |Production|Demo', c[1])):
            if c[1][0] == '1': continue
            for a, lo, hi in re.findall(r'(?:(E\d)-)?\bT(\d+)(?:\.\.T(\d+))?', c[4]):
                e = a or e
                for n in range(int(lo), int(hi or lo) + 1): out.setdefault(f'{e}-T{n}', c[1])
    for k in F: out.setdefault(k, '1 Walking skeleton')  # plan.md: every other ticket is in phase 1
    return out
F = files(); PH = phases()
todo = [k for k, (f, m) in F.items() if m['status'] != 'done']
nums = {k: m['issue']['number'] for k, (f, m) in F.items() if m.get('issue')}
oldnums = {m['key']: m['issue']['number'] for f in P.tree(OLD) if (m := P.parse(P.read(OLD, f))[0]).get('issue')}
oldpath = {m['issue']['number']: f for f in P.tree(OLD) if (m := P.parse(P.read(OLD, f))[0]).get('issue')}
new = sorted((k for k in todo if k not in nums), key=P.keynum)
assert len(F) == 160 and len(set(nums.values())) == len(nums)
person = [k for k in todo if nums.get(k) in oldpath and P.norm(P.render(oldpath[nums[k]], OLD, oldnums)) != P.norm(before[nums[k]]['body'])]
bad = {k: h for k in todo if (h := P.scan(P.title_of(F[k][1]), P.render(F[k][0], None, nums)) + re.findall(r'(?<![\w`/.@-])@[A-Za-z][\w-]*', re.sub(r'(?s)```.*?```|`[^`]*`', '', P.render(F[k][0], None, nums))))}
closed = [k for k in todo if nums.get(k) in before and before[nums[k]]['state'] != 'OPEN']
stale = [k for k in F if k not in todo and before[nums[k]]['title'] != P.title_of(F[k][1])]
print('open files', len(todo), 'new', len(new), 'no phase', [k for k in F if '-T' in k and k in todo and k not in PH])
print('live body differs from the old file:', person); print('sensitive or @:', bad); print('open file, closed issue:', closed); print('done, other title:', stale)
print('body > 65000:', [k for k in todo if len(P.render(F[k][0], None, nums)) > 65000], Counter(PH.get(k) for k in todo if '-T' in k))
if not WRITE: sys.exit()
assert not bad and not closed
P.writes = True
now = {i['number']: i for i in json.loads(P.gh('issue', 'list', '-R', REPO, '--state', 'all', '--limit', '1000', '--json', 'number,title,body,state'))}
byname = {i['title']: n for n, i in now.items()}
# 1. create (old issue titles that equal a new title are renamed first, so step 1 looks only at issues with no old file)
for k in new:
    f, m = F[k]; t = P.title_of(m); n = byname.get(t)
    if n in set(oldnums.values()): n = None
    if not n:
        n = int(P.gh_write('issue', 'create', '-R', REPO, '--title', t, '--label', 'ticket' if '-T' in k else 'epic', '--body', 'Text follows.').strip().rsplit('/', 1)[1]); print('created', k, n, flush=True)
    i = json.loads(P.gh('api', f'repos/{REPO}/issues/{n}'))
    s = open(f'{ROOT}/{f}').read(); assert s.count('\nissue: null\n') == 1, k
    v = json.dumps({'repo': REPO, 'number': n, 'id': i['id'], 'node_id': i['node_id'], 'url': i['html_url']}, separators=(',', ':'))
    open(f'{ROOT}/{f}', 'w').write(s.replace('\nissue: null\n', f'\nissue: {v}\n'))
F = files(); nums = {k: m['issue']['number'] for k, (f, m) in F.items()}; EPIC[9] = nums['E9']
f = f"{ROOT}/{F['E2-T3'][0]}"; s = open(f).read(); a = 'The number comes from the publish step of the tickets. Do not guess it.'
if a in s: open(f, 'w').write(s.replace(a, f"The number is {nums['E9']}."))
F = files()
# 2. titles and bodies
now = {i['number']: i for i in json.loads(P.gh('issue', 'list', '-R', REPO, '--state', 'all', '--limit', '1000', '--json', 'number,title,body,state'))}
def edit(n, t, b):
    x = now[n]
    if x['title'] == t and P.norm(x['body']) == P.norm(b): return
    if n in before: assert x['title'] in (before[n]['title'], t) and P.norm(x['body']) in (P.norm(before[n]['body']), P.norm(b)), ('changed by a person', n)
    P.gh_write('issue', 'edit', str(n), '-R', REPO, '--title', t, '--body-file', P.body_file(b)); print('edited', n, t, flush=True)
for k in sorted(todo, key=P.keynum):
    b = P.render(F[k][0], None, nums); assert '#NEW' not in b; edit(nums[k], P.title_of(F[k][1]), b)
# 3. parents
ID = {}; PAR = {}; c = None
while True:
    d = gql('query($c:String){repository(owner:"Keshav0375",name:"FinAdvisor"){issues(first:100,after:$c){pageInfo{endCursor hasNextPage}nodes{id number parent{number}}}}}', c=c)['repository']['issues']
    for x in d['nodes']: ID[x['number']] = x['id']; PAR[x['number']] = (x['parent'] or {}).get('number')
    if not d['pageInfo']['hasNextPage']: break
    c = d['pageInfo']['endCursor']
for k in todo:
    if '-T' not in k or k == 'E1-T8': continue
    e = EPIC[P.keynum(k)[0]]
    if PAR[nums[k]] != e:
        gql('mutation($e:ID!,$s:ID!){addSubIssue(input:{issueId:$e,subIssueId:$s,replaceParent:true}){issue{number}}}', e=ID[e], s=ID[nums[k]]); print('parent', k, PAR[nums[k]], '->', e, flush=True); time.sleep(.5)
# 4. board options: keep ids, so the values on items stay
FQ = 'query($p:ID!){node(id:$p){... on ProjectV2{fields(first:50){nodes{... on ProjectV2FieldCommon{id name} ... on ProjectV2SingleSelectField{options{id name color description}}}}}}}'
def fields(): return {f['name']: f for f in gql(FQ, p=PID)['node']['fields']['nodes'] if f}
B = fields()
def options(name, change):
    o = [dict(x) for x in B[name]['options']]; n = change([dict(x) for x in o])
    if n != o: gql('mutation($f:ID!,$o:[ProjectV2SingleSelectFieldOptionInput!]){updateProjectV2Field(input:{fieldId:$f,singleSelectOptions:$o}){projectV2Field{... on ProjectV2SingleSelectField{id}}}}', f=B[name]['id'], o=n); print('options', name, flush=True)
options('Epic', lambda o: [dict(x, name='E8 Observability and production') if x['name'].startswith('E8 ') else x for x in o] + ([] if any(x['name'].startswith('E9 ') for x in o) else [{'name': 'E9 End-to-end demo', 'color': 'GREEN', 'description': ''}]))
options('Lane', lambda o: o if any(x['name'] == 'L-DEMO' for x in o) else o + [{'name': 'L-DEMO', 'color': 'GREEN', 'description': ''}])
options('Phase', lambda o: o if any(x['name'] == 'Phase 5 Production' for x in o) else o + [{'name': 'Phase 5 Production', 'color': 'PURPLE', 'description': ''}])
options('Phase', lambda o: o if any(x['name'] == 'Demo' for x in o) else o + [{'name': 'Demo', 'color': 'GREEN', 'description': ''}])
B = fields()
# 5. items and fields. Status is set only for items new on the board.
def items(): return {i['content'].get('number'): i for i in json.loads(P.gh('project', 'item-list', '7', '--owner', 'Keshav0375', '--limit', '1000', '--format', 'json'))['items']}
I = items(); opt = lambda f, s: next(o['id'] for o in B[f]['options'] if o['name'].startswith(s))
for k in sorted(todo, key=P.keynum):
    n = nums[k]; m = F[k][1]; it = I.get(n)
    if '-T' in k:
        ph = 'Demo' if PH[k] == 'Demo' else 'Phase 5' if PH[k].startswith('Prod') else 'Phase ' + PH[k][0]
        pr = 'P0' if ph == 'Phase 0' else 'P1' if ph in ('Phase 1', 'Phase 2') else 'P2'
        want = {'Task ID': k, 'Epic': m['epic'] + ' ', 'Phase': ph, 'Priority': pr, 'Lane': LANE[m['epic']], 'Level': 'Task', 'Size': m['size'], 'Estimate': {'S': 2, 'M': 3}[m['size']]}
    else: want = {'Task ID': k, 'Epic': k + ' ', 'Lane': LANE[k], 'Level': 'Epic'}
    if k == 'E1-T8': want.pop('Epic'); want.pop('Lane')
    if not it: it = {'id': gql('mutation($p:ID!,$c:ID!){addProjectV2ItemById(input:{projectId:$p,contentId:$c}){item{id}}}', p=PID, c=ID[n])['addProjectV2ItemById']['item']['id']}
    if not it.get('status'): want['Status'] = 'Ready'
    have = {a.lower(): b for a, b in it.items()}; q = []
    for f, v in want.items():
        h = have.get(f.lower())
        if h == v or (isinstance(h, str) and 'options' in B[f] and h.startswith(v) and f != 'Size'): continue
        val = f'singleSelectOptionId:"{opt(f, v)}"' if 'options' in B[f] else f'number:{v}' if f == 'Estimate' else f'text:"{v}"'
        q.append(f'a{len(q)}:updateProjectV2ItemFieldValue(input:{{projectId:"{PID}",itemId:"{it["id"]}",fieldId:"{B[f]["id"]}",value:{{{val}}}}}){{projectV2Item{{id}}}}')
    if q: gql('mutation{' + ' '.join(q) + '}'); print('board', k, len(q), flush=True); time.sleep(.4)
print('DONE')
