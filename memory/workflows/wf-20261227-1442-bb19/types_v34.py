"""Labels story/spike/bug and board field "Ticket type" from the ticket files. Dry run by default; --write. Safe to run again."""
import glob, json, re, subprocess, sys
PID = 'PVT_kwHOBTMg2M4BqpYO'; R = 'Keshav0375/FinAdvisor'; FIELD = 'Ticket type'; W = '--write' in sys.argv
E = '/Users/keshav/Projects/sage/context/finadvisor/epic/'
def gh(*a, **k):
    r = subprocess.run(['gh', *a], capture_output=True, text=True, **k)
    if r.returncode or '"errors":' in r.stdout: raise SystemExit((r.stdout + r.stderr)[:600])
    return r.stdout
gql = lambda q: json.loads(gh('api', 'graphql', '--input', '-', input=json.dumps({'query': q})))['data']
T = {}
for p in glob.glob(E + 'E[0-9]-*/tickets/*.md'):
    s = open(p).read(); g = lambda k: json.loads(re.search(rf'^{k}: (.*)$', s, re.M)[1]); T[g('issue')['number']] = g('type')
assert len(T) == 150 and set(T.values()) <= {'story', 'spike', 'bug'}
labels = {l['name'] for l in json.loads(gh('label', 'list', '-R', R, '--limit', '100', '--json', 'name'))}
for n, c, d in (('story', '1D76DB', 'Coding work'), ('spike', 'FBCA04', 'A question to answer before the coding; first in its epic')):
    if n not in labels and W: gh('label', 'create', n, '-R', R, '--color', c, '--description', d); print('label', n)
Q = 'query{node(id:"%s"){... on ProjectV2{fields(first:50){nodes{... on ProjectV2SingleSelectField{id name options{id name}}}}}}}' % PID
def field(): return next((f for f in gql(Q)['node']['fields']['nodes'] if f.get('name') == FIELD), None)
f = field()
if not f and W:
    gql('mutation{createProjectV2Field(input:{projectId:"%s",dataType:SINGLE_SELECT,name:"%s",singleSelectOptions:[{name:"Spike",color:YELLOW,description:""},{name:"Story",color:BLUE,description:""},{name:"Bug",color:RED,description:""}]}){projectV2Field{... on ProjectV2SingleSelectField{id}}}}' % (PID, FIELD)); f = field(); print('field made')
lid = {l['name']: l['id'] for l in gql('query{repository(owner:"Keshav0375",name:"FinAdvisor"){labels(first:100){nodes{id name}}}}')['repository']['labels']['nodes']}
issues = {i['number']: i for i in json.loads(gh('issue', 'list', '-R', R, '--state', 'all', '--limit', '1000', '--json', 'number,id,labels'))}
items = {i['content'].get('number'): i for i in json.loads(gh('project', 'item-list', '7', '--owner', 'Keshav0375', '--limit', '1000', '--format', 'json'))['items']}
M = []
for n, t in T.items():
    if t not in {l['name'] for l in issues[n]['labels']}: M.append('addLabelsToLabelable(input:{labelableId:"%s",labelIds:["%s"]}){clientMutationId}' % (issues[n]['id'], lid.get(t)))
    it = items.get(n)
    if it and (it.get('ticket type') or it.get('ticket Type')) != t.title():
        o = next(o['id'] for o in f['options'] if o['name'] == t.title()) if f else None
        M.append('updateProjectV2ItemFieldValue(input:{projectId:"%s",itemId:"%s",fieldId:"%s",value:{singleSelectOptionId:"%s"}}){clientMutationId}' % (PID, it['id'], (f or {}).get('id'), o))
print('changes', len(M), 'not on board', sorted(set(T) - set(items)))
if W:
    for i in range(0, len(M), 15): gql('mutation{' + ' '.join(f'a{j}:{m}' for j, m in enumerate(M[i:i + 15])) + '}')
