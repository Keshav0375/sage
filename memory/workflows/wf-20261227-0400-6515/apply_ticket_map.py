#!/usr/bin/env python3
"""One-pass v3.3 renumbering of finadvisor tickets (ticket-map.md). Runs once from a clean start."""
import glob, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
C = os.path.abspath(HERE + '/../../../context/finadvisor') + '/'
E = C + 'epic/'
TODAY = '2026-12-27'
EDIT_LOG, OWNER_LOG = [], []

if glob.glob(E + 'E[0-8]-*/tickets/E2-T14-*'):
    sys.exit('E2-T14 exists: already applied, refusing to run')


def read(f):
    with open(f, encoding='utf-8') as h:
        return h.read()


def write(f, s):
    os.makedirs(os.path.dirname(f), exist_ok=True)
    with open(f, 'w', encoding='utf-8') as h:
        h.write(s)


MAP = read(HERE + '/ticket-map.md')
sec = lambda n: MAP.split(f'\n## {n}.')[1].split('\n## ')[0]
cells = lambda line: [c.strip() for c in line.strip().strip('|').split('|')]
MOVES = [cells(l) for l in sec(1).split('\n') if re.match(r'\| E\d-T', l)]
KEYS = {b: a for b, a, *_ in MOVES if a != 'removed'}
NEW = [cells(l) for l in sec(2).split('\n') if re.match(r'\| (NEW-|jobs|E8-T9)', l)]
DEPS = {}
for l in sec(3).split('\n'):
    if re.match(r'\| E\d-T', l):
        k, d = cells(l)[:2]
        DEPS[k] = re.findall(r'E\d-T\d+', d.split('(')[0])
assert len(MOVES) == 25 and len(KEYS) == 24 and len(NEW) == 11, (len(MOVES), len(KEYS), len(NEW))

KEY = re.compile(r'(?<![A-Za-z0-9_-])E\d-T\d+(?![0-9])')
URL = re.compile(r'(https?://[^\s)\]"]+)')
TOK = re.compile('\x00(\\d)\\.(\\d+)\x00')


def final(text):
    """Placeholder for a key that is already final, so the mapping pass does not touch it."""
    return KEY.sub(lambda m: '\x00%s.%s\x00' % tuple(re.findall(r'\d+', m[0])), text)


def mapkeys(line):
    if re.match(r'(branch|pr|issue):', line):
        return line
    parts = URL.split(line)
    parts[::2] = [KEY.sub(lambda m: final(KEYS[m[0]]) if m[0] in KEYS else m[0], p) for p in parts[::2]]
    return ''.join(parts)


def unfinal(s):
    return TOK.sub(lambda m: f'E{m[1]}-T{m[2]}', s)


# ---- files in scope
paths = [f for f in glob.glob(E + '**/*.md', recursive=True) if '/_v2/' not in f and not f.endswith('/ticket-renumber.md')]
paths += [f for x in ('md', 'mmd', 'py', 'svg') for f in glob.glob(C + 'arch/**/*.' + x, recursive=True)]
paths.append(C + 'state.md')
S = {f: read(f) for f in paths}
ORIG = dict(S)
rel = lambda f: os.path.relpath(f, C)


def find(name):
    hit = [f for f in S if re.search(name, rel(f))]
    assert len(hit) == 1, (name, hit)
    return hit[0]


def sub(name, old, new, note, count=1, line=None):
    """Exact override on the original text. `new` holds final keys; `line` limits it to lines holding that text."""
    f = find(name)
    lines = S[f].split('\n')
    hits = 0
    for i, l in enumerate(lines):
        if (line is None or line in l) and old in l:
            hits += l.count(old)
            lines[i] = l.replace(old, final(new))
            EDIT_LOG.append(f'{rel(f)}:{i + 1} -> {note}')
    assert hits == count, f'{name}: {old!r} found {hits}, expected {count}'
    S[f] = '\n'.join(lines)


# ---- ranges
sub('epic/README', 'E7-T19, E4-T11, E7-T20..T24', 'E8-T8, E4-T11, E8-T9, E8-T11, E8-T13, E8-T19, E8-T20', 'range E7-T20..T24 -> list')
sub('epic/plan', 'E7-T4, E7-T5, E7-T8..T11', 'E7-T3, E7-T6, E7-T9..T11, E7-T13', 'range E7-T8..T11 -> E7-T9..T11, E7-T13')
sub('E7-T6-pr-ci', 'E7-T5 to E7-T9', 'E7-T6 to E7-T10', 'range E7-T5..T9 -> E7-T6 to E7-T10')
sub('E7-infra-and-delivery/epic', 'E7-T1..T3, E7-T5, E7-T8..T11, E7-T13, E7-T15, E7-T16, E7-T18',
    'E7-T1, E7-T2, E7-T6, E7-T9..T11, E7-T13, E7-T15, E7-T17, E7-T18, E7-T20', 'range E7-T1..T3, T8..T11 -> list')
sub('14-delivery', 'E7-T20 to E7-T23', 'E8-T9, E8-T11, E8-T13, E8-T19', 'range E7-T20..T23 -> list')
sub('E8-T8-prod-alarms', 'E7-T20 to E7-T22', 'E8-T9, E8-T11, E8-T13', 'range E7-T20..T22 -> list')

# ---- old E8-T9 with a non-default target
sub('15-images', 'E8-T9', 'E8-T15', 'E8-T9 -> E8-T15', line='signature')
sub('16-everything', 'E8-T9', 'E8-T15', 'E8-T9 -> E8-T15 (image promotion)', line='| Image promotion, signing |')
sub('16-everything', 'E8-T9', 'E8-T17', 'E8-T9 -> E8-T17 (weekly digest)', line='| Weekly digest job |')
sub('16-everything', 'E7-T5, E7-T8, E7-T22', 'E7-T8, E7-T9, E8-T13', 'E7-T5 row -> E7-T8, E7-T9, E8-T13')

# ---- old E7-T2 (removed)
sub('E2-T1-spike', 'is a later ticket, E7-T2, which adds to the same note.',
    'was removed, because Kong has no edge routes.', 'E7-T2: edge part removed sentence')
sub('epic/plan', 'E7-T1, E7-T2, E7-T3, E4-T1', 'E7-T1, E7-T2, E4-T1', 'E7-T2 list entry deleted (old E7-T3 -> E7-T2)')
sub('epic/plan', 'S-K1 (model and edge parts)', 'S-K1 (model part)', 'edge part removed')
sub('epic/plan', 'E7-T7 adds the edge routes to it (ECS wiring is E7-T8)',
    'E7-T7 turns it into the `fa-kong` service image (ECS wiring is E7-T9)', 'P2: no edge routes')
f = find('epic/plan')
row = [l for l in S[f].split('\n') if l.startswith('| Edge plugin set (E7-T7)')]
assert len(row) == 1
EDIT_LOG.append(f'epic/plan.md:{S[f].split(chr(10)).index(row[0]) + 1} -> E7-T2: conditional-work row "Edge plugin set" deleted')
S[f] = S[f].replace(row[0] + '\n', '')
S[f] = re.sub(r'(?m)^\| E7-T2 \| Spike S-K1, edge part.*\n', '', S[f])  # lane table row, regenerated later
sub('epic/plan', '| M | E7-T2, E2-T2 |', '| M | E2-T2 |', 'E7-T2 list entry deleted (lane table)')
f = find('E7-infra-and-delivery/epic')  # Scope list is rewritten below; only drop the old entries here
S[f] = re.sub(r'(?m)^- E7-T2 spike S-K1.*\n', '', S[f])
S[f] = S[f].replace('(depends on E7-T2 and E2-T2)', '(depends on E2-T2)')
EDIT_LOG.append('epic/E7-infra-and-delivery/epic.md -> E7-T2 scope entry deleted, "(depends on E7-T2 and E2-T2)" -> "(depends on E2-T2)"')
sub('E2-T12-api', 'Kong fuses (E7-T2, E7-T7)', 'Kong fuses (E7-T7)', 'E7-T2 list entry deleted')
sub('E7-T7-kong', 'as E7-T2 recorded', 'as the spike recorded', 'E7-T2 -> "the spike"')
sub('E7-T7-kong', 'substitutions E7-T2 recorded', 'substitutions the spike recorded', 'E7-T2 -> "the spike"')
f = find('v2-ticket-map')
lines = S[f].split('\n')
for i, l in enumerate(lines):
    c = l.split(' | ')
    if l.startswith('| ') and len(c) >= 6:  # only the target column changes
        if c[4] == 'E7-T2':
            c[4] = final('E2-T1')
            EDIT_LOG.append(f'epic/v2-ticket-map.md:{i + 1} -> E7-T2 target -> E2-T1 (SSE spike; model part keeps /llm SSE)')
        c[4] = mapkeys(c[4])
        lines[i] = ' | '.join(c)
S[f] = '\n'.join(lines)
V2 = f

# ---- "new ticket" in arch
TITLES = {
    'api edge middleware': 'E2-T14', 'terraform/github and scheduled drift workflow': 'E7-T4',
    'jobs schema-check': 'E7-T12', 'terraform/dns-prod': 'E8-T10', 'infra-prod.yml workflow': 'E8-T12',
    'prod tenants, users and first corpus': 'E8-T18', 'ops scripts as code': 'E8-T21',
    'kustomize base and kind CI job': 'E8-T23'}
sub('decision-logs', 'get a code path (new ticket: ops scripts as code)',
    'get a code path (E8-T21 for the Langfuse part, E8-T18 for the Cognito users)', 'ops scripts: Langfuse E8-T21, Cognito E8-T18')
sub('16-everything', 'E7-T10, new ticket: ops scripts as code, new ticket: prod tenants, users and first corpus',
    'E7-T11, E8-T18', 'Cognito users row -> E7-T11, E8-T18')
sub('16-everything', 'A "new ticket" has no number yet.\n' if False else 'A "new ticket" has no number yet.', '', 'sentence deleted')
f = find('16-everything')
S[f] = re.sub(r'\n\n\n+', '\n\n', S[f])
for f in [x for x in S if '/arch/' in x]:
    for title, key in TITLES.items():
        S[f] = re.sub(r'\bNew ticket: ' + re.escape(title), final(f'Ticket {key}'), S[f])
        S[f] = re.sub(r'\bnew ticket: ' + re.escape(title), final(key), S[f])

# ---- mapping pass (frontmatter depends_on of the removed key is dropped first)
for f in S:
    if '/tickets/' in f:
        S[f] = re.sub(r'(?m)^(depends_on: \[.*?)"E7-T2", ', r'\1', S[f])
    if f != V2:
        assert 'E7-T2-spike-s-k1' in f or not re.search(r'(?<![\w-])E7-T2(?!\d)', TOK.sub('', S[f])) \
            or not ORIG[f].count('E7-T2'), f'unhandled old E7-T2 in {rel(f)}'
        S[f] = '\n'.join(mapkeys(l) for l in S[f].split('\n'))
    S[f] = unfinal(S[f])

# ---- anchors
for f in S:
    if f.startswith(E):
        S[f] = S[f].replace('#86-kong-at-the-edge-ingest-scan-and-the-numeric-gate',
                            '#86-edge-without-kong-ingest-scan-and-the-numeric-gate')
        S[f] = S[f].replace('#1210-config-keys-names-proposed-values-from-the-decision', '#1210-config-keys-v31-target')
f = find('E0-foundation/epic')
for old, new in [('01-context-and-goals.md#1 (gap map)', '01-context-and-goals.md#14-mvp-critical-gaps-and-where-v3-fixes-them'),
                 ('06-interfaces-and-contracts.md#6.6 (config keys)', '06-interfaces-and-contracts.md#66-configuration-keys'),
                 ('04-components-and-responsibilities.md#4 (compute shape)', '04-components-and-responsibilities.md#411-platform-services-and-deployment-view')] + \
        [(f'"ADR-{n}"', f'"decision-logs.md#adr-{n}"') for n in ('005', '006', '018', '019', '021')]:
    assert old in S[f], old
    S[f] = S[f].replace(old, new)


# ---- frontmatter helpers
def setfm(text, **kv):
    head, body = text.split('\n---\n', 1)
    for k, v in kv.items():
        head, n = re.subn(rf'(?m)^{k}: .*$', lambda _: f'{k}: {json.dumps(v)}', head)
        assert n == 1, k
    return head + '\n---\n' + body


def getfm(text, k):
    return json.loads(re.search(rf'(?m)^{k}: (.*)$', text.split('\n---\n')[0])[1])


# ---- ticket files: delete, rename, move, frontmatter
removed = find(r'/tickets/E7-T2-spike-s-k1')
os.remove(removed)
del S[removed], ORIG[removed]
DIRS = {os.path.basename(d)[:2]: os.path.basename(d) for d in glob.glob(E + 'E[0-8]-*')}
out = {}
for f, s in S.items():
    target = f
    if '/tickets/' in f:
        old = getfm(ORIG[f], 'key')
        key = KEYS.get(old, old)
        epic = key[:2]
        target = f'{E}{DIRS[epic]}/tickets/{key}{os.path.basename(f)[len(old):]}'
        kv = {'key': key, 'epic': epic}
        if key in DEPS:
            kv['depends_on'] = DEPS[key]
        s = setfm(s, **kv)
        frozen = old[:2] in ('E0', 'E1') or old == 'E2-T1'
        if s != ORIG[f] and not frozen:
            s = setfm(s, updated=TODAY)
        for i, l in enumerate(s.split('\n'), 1):
            if 'E7-T6' in l and re.search(r'task def|run-task|job cont', l):
                OWNER_LOG.append(f'{rel(target)}:{i} (E7-T6 named; job definitions are now E7-T8)')
    assert target not in out
    out[target] = s
for f in S:
    if f not in out:
        os.remove(f)
for f, s in out.items():
    if ORIG.get(f) != s:
        write(f, s)

# ---- stubs for new tickets
dd = lambda n, a: f'deep-dive/{n}.md#{a}'
CODE = dd('16-everything-as-code', '162-what-is-code')
PROD = dd('14-delivery-workflows', '1441-prod-environment-d42-adr-059')
CONTRACT = dd('14-delivery-workflows', '145a-per-workflow-contract')
ADR = {69: 'kubernetes-manifests-outside-the-release-path', 70: 'the-api-is-the-edge-and-kong-is-internal-only',
       73: 'images-are-built-once-promoted-by-digest-and-signed', 77: 'everything-as-code',
       66: 'production-delivery-alarms-and-load-tests'}
adr = lambda n: f'decision-logs.md#adr-0{n}-{ADR[n]}'
STUBS = {
    'E2-T14': ([dd('08-security-and-privacy', '83-network-and-iam-d18-d19-d20-d22'),
                dd('08-security-and-privacy', '86-edge-without-kong-ingest-scan-and-the-numeric-gate'), adr(70)],
               ['Replace the two request middlewares of the api with plain ASGI edge middleware.',
                'It strips identity and `X-FA-*` headers and builds the `/llm` headers from scratch.',
                'It adds a 16 KB body limit, a fuse per process and a check of the client `X-Request-Id`.',
                'It takes over the `X-FA-*` strip test of the removed edge spike.',
                'A forged-header test and a test that the E2-T9 ping still arrives prove it.']),
    'E7-T4': ([CODE, CONTRACT, adr(77)],
              ['Put GitHub rulesets and environments in `terraform/github/`.',
               'Add a scheduled `terraform plan` workflow that finds drift (daily is an ASSUMPTION).',
               'The drift job reads with the role `plan-ro`.',
               'The first apply and each later change run from a laptop, with the plan in the PR.']),
    'E7-T8': ([dd('14-delivery-workflows', '144-environments-and-iac'), CODE,
               dd('16-everything-as-code', '163-who-owns-the-image-digest')],
              ['Add the small stack `terraform/jobs/`, with job task definitions only.',
               'It holds `migrate`, `seed`, ingest, `eval-probe`, `schema-check`, ledger import and the ops jobs.',
               'Its input is the image digests. It is applied after the images exist and before `migrate`.',
               'Task and execution roles, security groups and log groups stay in `core`.']),
    'E7-T12': ([CODE, CONTRACT],
               ['Add `jobs schema-check` to the `fa-api` image.',
                'It reads columns, indexes, policies, role flags, grants and `alembic_version`.',
                'It compares them with a committed fingerprint.',
                'CI regenerates the fingerprint from the migrations on an empty PG17 and compares.',
                'It runs after migrate, and daily in prod.']),
    'E8-T10': ([PROD, CODE, adr(77)],
               ['Add `terraform/dns-prod/`: the zone and the ACM certificates, with DNS validation.',
                'The certificates are for `origin.`, `app.` and the internal Kong name.',
                'The stack outputs the certificate ARNs.',
                'The alias records for `origin.` and the internal Kong name are in `core`, not here.']),
    'E8-T12': ([PROD, CONTRACT, adr(66)],
               ['Add `.github/workflows/infra-prod.yml`: plan, `prod` environment approval, apply.',
                'It applies `dns-prod`, `core` and `edge` with the role `prod-deploy`.',
                'It takes no image digest.']),
    'E8-T15': ([dd('15-images-and-rollback', '153-promotion-and-signing'), adr(73)],
               ['Promote images from the demo account to prod.',
                'Copy by digest, compare the digests, sign and verify.',
                'Part (a) of the former deploy-prod ticket.']),
    'E8-T17': ([dd('15-images-and-rollback', '154-retention-and-weekly-check'), CODE],
               ['Add the `weekly-digest` job.',
                'It scans the deployed images again.',
                'It checks that the deployed digests still exist.',
                'Part (c) of the former deploy-prod ticket.']),
    'E8-T18': ([PROD, CONTRACT, CODE],
               ['Add `.github/workflows/ops-prod.yml`, with approval and the role `prod-deploy`.',
                'Actions: `tenant-create`, `user-create` (Cognito user and `users` row together) and `ingest`.',
                'Create the first tenants and users, the smoke tenant and its user, and the first public corpus.',
                'Add the `index-flip` action for the job that E7-T20 builds.',
                'The smoke tenant exists before the first `deploy-prod` with scope `all`.']),
    'E8-T21': ([CODE, adr(77)],
               ['Keep Langfuse datasets, score configs and model prices in git.',
                '`scripts/ops/langfuse_sync.py` sends them to Langfuse and has a `--check` mode.',
                'Confirm each Langfuse endpoint in this ticket.']),
    'E8-T23': ([dd('14-delivery-workflows', '143-pr-ci-d17'), adr(69)],
               ['Add the kustomize base `deploy/k8s/` and a `kind` CI job.',
                'The manifests are outside the release path and are not deployed.',
                'Last ticket of E8. Nothing depends on it.',
                'If the job is red for 30 days, fix it or delete it.']),
}
for label, key, size, title, deps, fname in NEW:
    refs, summary = STUBS[key]
    meta = {'key': key, 'title': title, 'epic': key[:2], 'repo': 'FinAdvisor', 'size': size, 'status': 'todo',
            'depends_on': DEPS.get(key) or re.findall(r'E\d-T\d+', deps), 'arch_refs': refs,
            'issue': None, 'branch': None, 'pr': None, 'updated': TODAY}
    assert sorted(meta['depends_on']) == sorted(re.findall(r'E\d-T\d+', deps)), key
    write(f'{E}{DIRS[key[:2]]}/tickets/{fname}',
          '---\n' + ''.join(f'{k}: {json.dumps(v)}\n' for k, v in meta.items()) + '---\n## Summary\n'
          + '\n'.join(summary) + '\n')

# ---- ticket-renumber.md: append
rn = E + 'ticket-renumber.md'
text = read(rn)
rows = [f'| {b} | {a} | {i} | {t} |' for b, a, i, t in MOVES]
rows += [f'| new | {k} | none yet | {t} |' for _, k, _, t, _, _ in NEW]
write(rn, text + ('' if text.endswith('\n') else '\n') + '\n## 2026-12-27 v3.3\n\n'
      '| Before | After | Issue | Title |\n|---|---|---|---|\n' + '\n'.join(rows) + '\n\n'
      'E8-T9 is split (the file moves to E8-T16; E8-T15 and E8-T17 are new); E7-T2 (#364) is removed.\n')


# ---- epic.md
def epic(prefix):
    return glob.glob(f'{E}{prefix}-*/epic.md')[0]


def edit_epic(prefix, deps=None, title=None, refs=None, fn=None):
    f = epic(prefix)
    s = read(f)
    kv = {'updated': TODAY}
    if deps:
        kv['depends_on'] = deps
    if title:
        kv['title'] = title
    if refs:
        kv['arch_refs'] = refs(getfm(s, 'arch_refs'))
    s = setfm(s, **kv)
    if fn:
        s = fn(s)
    write(f, s)


def rep(old, new):
    def go(s):
        assert old in s, old
        return s.replace(old, new)
    return go


def chain(*fns):
    def go(s):
        for fn in fns:
            s = fn(s)
        return s
    return go


def section(name, body):
    def go(s):
        s, n = re.subn(rf'(?ms)^## {name}\n.*?(?=^## |\Z)', lambda _: f'## {name}\n{body.strip()}\n\n', s)
        assert n == 1, name
        return s
    return go


PROD_REFS = [PROD, adr(66)] + [r for r in getfm(read(epic('E7')), 'arch_refs')
                              if re.search('adr-06[456]-|1441-prod', r)]
edit_epic('E2', fn=chain(
    rep('Thirteen tickets, in build order.', 'Fourteen tickets, in build order.'),
    rep('- E2-T13: custom Kong plugin `langfuse-tracer`, one generation per call with no text.',
        '- E2-T13: custom Kong plugin `langfuse-tracer`, one generation per call with no text.\n'
        '- E2-T14: api edge middleware: header strip, body limit, fuse, request id.'),
    rep('- E7: edge routes `/v1/*`, `X-FA-*` stripping of edge traffic, edge spike, AWS deployment.', '- E7: AWS deployment.')))
edit_epic('E5', deps=['E0', 'E4'])

E7_BODY = [
    section('Goal', "Lane L-INFRA: everything on AWS is Terraform. This epic builds the demo profile (ADR-059): environments are built from nothing by manual-dispatch workflows and destroyed after use. Stacks: `bootstrap` (kept), then per env `core`, `edge`, `jobs` and `app`. It also turns the Kong of E2 into the internal `fa-kong` service and builds the `env-up`, `env-down` and `sweep` workflows, the TTL reaper, the drills and the release/rollback path. Destroy and proof of destroy belong to the walking skeleton, not a later chore. The prod profile is in E8."),
    section('Scope', """Tickets (see plan.md section 3):
- E7-T1 spike S-A1 (CloudFront on the free plan, SSE, 30 s read timeout)
- E7-T2 spike Lambda + EventBridge on the free plan
- E7-T3 Terraform `bootstrap`
- E7-T4 `terraform/github` and the scheduled drift workflow
- E7-T5 PR CI v3 deltas
- E7-T6 Terraform `core`
- E7-T7 `fa-kong` service image and DB-less `kong.yml`
- E7-T8 Terraform `jobs`: job task definitions
- E7-T9 Terraform `app`
- E7-T10 Terraform `edge`
- E7-T11 `env-up` workflows 1a-1g
- E7-T12 `jobs schema-check`
- E7-T13 `env-down` and `sweep`
- E7-T14 structured JSON logging with redaction
- E7-T15 skeleton smoke `80-smoke` (phase 1 gate)
- E7-T16 release gate, `eval-run` workflow and the deterministic CI gate (the eval harness itself is E5)
- E7-T17 TTL reaper
- E7-T18 release and rollback
- E7-T19 erasure ledger, proof and drill
- E7-T20 `reindex-drill` and `erasure-drill`

Out of scope: application code and its tests (other lanes), CloudWatch alarms and dashboards (E8), the eval harness and `eval-run` job (E5), the whole prod profile (E8), real clients, a second region, any paid plan upgrade of the demo account."""),
]
f7 = read(epic('E7'))
exit7 = re.search(r'(?ms)^## Exit criteria\n(.*?)(?=^## |\Z)', f7)[1]
prod_line = [l for l in exit7.split('\n') if l.startswith('Prod (14.10):')]
assert len(prod_line) == 1
edit_epic('E7', deps=['E0', 'E1', 'E2', 'E3', 'E4', 'E5', 'E6'],
          refs=lambda r: [x for x in r if not re.search('adr-06[456]-|1441-prod', x)],
          fn=chain(*E7_BODY,
                   rep('ADR-041 (CloudFront, ALB, Kong at the edge)', 'ADR-041 (CloudFront, ALB; the Kong edge role is replaced by ADR-070)'),
                   rep(', ADR-064 (request limits, HTTPS origin), ADR-065 (recovery), ADR-066 (prod delivery and load tests).', '.'),
                   rep(prod_line[0] + '\n', '')))

edit_epic('E8', deps=['E0', 'E1', 'E2', 'E4', 'E7'], title='Observability and production',
          refs=lambda r: r + [x for x in dict.fromkeys(PROD_REFS + ['decision-logs.md#adr-059-two-profiles-demo-and-prod', adr(69)]) if x not in r],
          fn=chain(
    section('Goal', "Lane L-OBS: learn how production LLM observability fits inside free tiers, then run the prod profile. Observability: JSON logs with a trace id and redaction, OpenTelemetry to X-Ray (OTLP with SigV4), at most 10 CloudWatch EMF metrics in demo (14 in prod), one dashboard, 4 alarms to one SNS topic in demo (12 in prod), a Langfuse Hobby unit counter and sampler, the spend ledger export that lets month-to-date survive env-down, and the v3 `/readyz` checks. Production (ADR-059): prod is always on, in its own AWS account, changed by an approved deploy; prod work does not block the demo. The last ticket adds Kubernetes manifests outside the release path."),
    section('Scope', """Tickets (see plan.md section 3):
- E8-T1 spike S-O1 (OTLP with SigV4 to X-Ray from Python)
- E8-T2 OTel tracing to X-Ray (fallback ADOT, then logs-only)
- E8-T3 EMF metrics (10 in demo, 14 in prod) and one dashboard
- E8-T4 four demo alarms, the 60 s spend gauge and SLOs to the SNS topic
- E8-T5 Langfuse unit counter and sampler, sampling by hash of the trace id
- E8-T6 spend ledger export at env-down
- E8-T7 `/readyz` v3 checks (ignores Valkey; red during an erasure replay)

Production (after the phase 1 to 4 gates; the demo works without them):
- E8-T8 replay erasures from S3 after a database restore
- E8-T9 prod account stack and blocked destroy tools
- E8-T10 `terraform/dns-prod`: zone and certificates
- E8-T11 prod data: RDS Multi-AZ with backups, ElastiCache for Valkey
- E8-T12 `infra-prod` workflow with approval
- E8-T13 prod app: tasks in 2 zones, autoscaling, scheduled floor
- E8-T14 prod alarms, OpenAI tier-cap alarm, Langfuse Core sampling
- E8-T15 promote images to prod: copy by digest, compare, sign, verify
- E8-T16 `deploy-prod` with approval and alarm rollback
- E8-T17 `weekly-digest` job
- E8-T18 `ops-prod`: first prod tenants, users and corpus
- E8-T19 prod edge: own domain, HTTPS origin, WAF rate rule
- E8-T20 restore drill
- E8-T21 Langfuse datasets, score configs and model prices from git
- E8-T22 load test with a stub OpenAI

Kubernetes (last):
- E8-T23 kustomize base and `kind` CI job

Out of scope: the Langfuse SDK wrapper itself (E0-T8), the gateway ledger and tenant budgets (E2-T5, E2-T11), the `langfuse-tracer` Kong plugin (E2-T13), Terraform of the demo stacks and the bootstrap SNS topic (E7), the online judge (E5), AWS Budgets definitions (E7 bootstrap), real clients, a second region."""),
    rep('and ADR-066 (prod alarms, Langfuse Core with sampling).',
        'and ADR-066 (prod delivery, alarms and load tests). Production: ADR-059 (demo and prod), ADR-064 (request limits, HTTPS origin), ADR-065 (recovery). Kubernetes: ADR-069.'),
    rep('- Prod: 14 custom metric names and 12 alarms exist (E8-T14).',
        '- Prod: 14 custom metric names and 12 alarms exist (E8-T14).\n- ' + prod_line[0]),
))

# ---- epic/README.md
f = E + 'README.md'
s = read(f)
for old, new in [
    ('# Epics (v3.2, AWS)', '# Epics (v3.3, AWS)'),
    ('synced to v3; the v3.1 and v3.2 changes are not published yet', 'synced to v3; the v3.1, v3.2 and v3.3 changes are not published yet'),
    ('(E0 first, E8 last), except the Production phase of plan.md;', '(E0 first, E8 last); E4-T11 alone waits for the Production phase of plan.md;'),
    ('| E2 | L-GATEWAY | LLM gateway and answer workflow | 13 |', '| E2 | L-GATEWAY | LLM gateway and answer workflow | 14 |'),
    ('| E7 | L-INFRA | Infra and delivery | 24 |', '| E7 | L-INFRA | Infra and delivery | 20 |'),
    ('| E8 | L-OBS | Observability | 10 |', '| E8 | L-OBS | Observability and production | 23 |'),
    ('Total: 9 epics, 111 tickets.', 'Total: 9 epics, 121 tickets.'),
    ('no demo ticket depends on them.\n',
     'no demo ticket depends on them.\n'
     'v3.3 (2026-12-27): Kong is internal only and everything is code (ADR-068..077). E7 is the demo on AWS only; E8 is observability, then production, '
     'then Kubernetes (E8-T23). 11 new ticket files, one removed ticket, 121 in total. Map: [ticket-renumber.md](ticket-renumber.md).\n'),
    ('updated: "2026-12-26"', f'updated: "{TODAY}"')]:
    assert old in s, old
    s = s.replace(old, new, 1)
write(f, s)

# ---- epic/plan.md (lane tables and the critical path row come from check_plan.py --write)
f = E + 'plan.md'
s = read(f)
for old, new in [
    ('(v3.2, AWS)', '(v3.3, AWS)'),
    ('12 new tickets, 111 in total)', '12 new tickets, 111 in total); v3.3 on 2026-12-27 (Kong internal only, everything as code, ADR-068..077; 121 tickets)'),
    ('Binding plan for the v3.2 architecture.', 'Binding plan for the v3.3 architecture.'),
    ('[decision-v3.2](../library/research/r5/decision-v3.2.md) (D41-D50, ADR-058..067), ',
     '[decision-v3.2](../library/research/r5/decision-v3.2.md) (D41-D50, ADR-058..067), [decision-v3.3](../library/research/r6/decision-v3.3.md) (ADR-068..077), '),
    ('Terraform bootstrap/core/app/edge, all workflows, Kong edge routes and plugins, ALB/CloudFront/WAF, sweep, TTL; prod account, stacks, deploy, restore drill, load test',
     'demo profile: Terraform bootstrap/core/jobs/app/edge and github, demo workflows, `fa-kong` service image, ALB/CloudFront/WAF, sweep, TTL'),
    ('readiness; prod alarms and sampling', 'readiness; then production (prod account, stacks, deploy, ops, restore drill, load test) and last Kubernetes'),
    ('Kong 3.9.5 edge, CloudFront + ALB', 'internal Kong service, CloudFront + ALB'),
    ('restore drill (E8-T20) and load test (E8-T22) pass before launch | E8-T8, E4-T11, E8-T9, E8-T11, E8-T13, E8-T19, E8-T16, E8-T20, E8-T22, E8-T14 |',
     'restore drill (E8-T20) and load test (E8-T22) pass before launch | E4-T11, E8-T8..T22 |')]:
    assert old in s, old
    s = s.replace(old, new, 1)
a = s.index('Then epics run strictly one at a time:')
b = s.index('\n', a)
s = s[:a] + ('Then epics run strictly one at a time: E3, E4, E5, E6, E7, E8. E7 is the demo only. E8 is observability (E8-T1..T7), then the Production '
             'phase (E8-T8..T22, after the phase 1 to 4 gates; E4-T11 is built with it), then Kubernetes (E8-T23), which nothing depends on. '
             'No demo ticket depends on a Production ticket, so prod work cannot block the demo.') + s[b:]
write(f, s)

print('OVERRIDES')
print('\n'.join(EDIT_LOG))
print('OWNER LOOKS WRONG')
print('\n'.join(OWNER_LOG))
