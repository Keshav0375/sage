#!/usr/bin/env python3
"""One-pass ticket splits (split-map.md). --root <finadvisor copy> for a dry run; --final-map only writes ticket-map-final.md."""
import argparse, glob, json, os, re, subprocess, sys

W = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(W + '/../../..')
ap = argparse.ArgumentParser()
ap.add_argument('--root')
ap.add_argument('--final-map', action='store_true')
args = ap.parse_args()
C = os.path.abspath(args.root or REPO + '/context/finadvisor') + '/'
E = C + 'epic/'
OUT = C + '_out/' if args.root else W + '/'
TODAY, BASE, TOTAL = '2026-12-27', '7449ce2', 130
REMOVED_TITLE = '[Removed] Spike S-K1, edge part: Kong 3.9.5 SSE no-buffer and unlicensed edge plugins'


def read(f):
    with open(f, encoding='utf-8') as h:
        return h.read()


def write(f, s):
    os.makedirs(os.path.dirname(f), exist_ok=True)
    with open(f, 'w', encoding='utf-8') as h:
        h.write(s)


def cells(line):
    return [c.strip() for c in line.strip().strip('|').split('|')]


def num(k):
    return tuple(map(int, re.findall(r'\d+', k)))


def section(text, n):
    return text.split(f'\n## {n}.')[1].split('\n## ')[0]


def getfm(text, k):
    return json.loads(re.search(rf'(?m)^{k}: (.*)$', text.split('\n---\n')[0])[1])


def setfm(text, **kv):
    head, body = text.split('\n---\n', 1)
    for k, v in kv.items():
        head, n = re.subn(rf'(?m)^{k}: .*$', lambda _: f'{k}: {json.dumps(v)}', head)
        assert n == 1, k
    return head + '\n---\n' + body


# ---- maps
SPLIT_MAP = read(W + '/split-map.md')
KEYS, PAIRS, pend = {}, [], []  # today -> final (main); (today, main final, other final)
for l in section(SPLIT_MAP, 1).split('\n'):
    c = cells(l) if l.startswith('|') else []
    if len(c) < 4 or not re.match(r'E\d-T\d+$', c[1]):
        continue
    if c[0] != '-':
        KEYS[c[0]] = c[1]
    if c[2]:
        pend.append(c)
        if len(pend) == 2:
            main = next(x for x in pend if 'main' in x[2])
            other = next(x for x in pend if x is not main)
            PAIRS.append((main[0], main[1], other[1], other[3]))
            pend = []
assert len(PAIRS) == 9 and not pend, PAIRS
PARTS = {old: sorted([m, o], key=num) for old, m, o, _ in PAIRS}
SPLIT = {p[0]: p for p in PAIRS}
NEWKEYS = {p[2] for p in PAIRS}
FIRSTMAP = {c[0]: c[1] for c in (cells(l) for l in section(read(W + '/ticket-map.md'), 1).split('\n'))
            if re.match(r'E\d-T\d+$', c[0])}
assert FIRSTMAP.pop('E7-T2') == 'removed'


def tickets(root_e):
    return sorted(glob.glob(root_e + 'E[0-8]-*/tickets/*.md'))


def base_tickets():
    """(key, issue number or None) of every ticket at commit BASE."""
    def git(*a):
        return subprocess.run(['git', '-C', REPO, *a], capture_output=True, text=True, check=True).stdout
    out = []
    for f in git('ls-tree', '-r', '--name-only', BASE, 'context/finadvisor/epic/').split():
        if re.search(r'/epic/E\d-[^/]+/tickets/[^/]+\.md$', f):
            t = git('show', f'{BASE}:{f}')
            out.append((getfm(t, 'key'), (getfm(t, 'issue') or {}).get('number')))
    return out


def to_final(before):
    today = FIRSTMAP.get(before, before)
    return KEYS.get(today, today)


def now_tickets():
    out = {}
    for f in tickets(E):
        t = read(f)
        k = getfm(t, 'key')
        assert k not in out, 'duplicate key ' + k
        out[k] = (getfm(t, 'title'), getfm(t, 'size'), (getfm(t, 'issue') or {}).get('number'))
    return out


def final_map():
    now, base = now_tickets(), base_tickets()
    by_issue = {i: k for k, i in base if i}
    rows = [f'| {by_issue[i]} | {k} | #{i} | {t} |' for k, (t, _, i) in sorted(now.items(), key=lambda x: num(x[0])) if i]
    for k, (_, _, i) in now.items():
        assert not i or to_final(by_issue[i]) == k, f'#{i}: {by_issue[i]} should be {to_final(by_issue[i])}, is {k}'
    free = [f'| {k} | {t} | {s} |' for k, (t, s, i) in sorted(now.items(), key=lambda x: num(x[0])) if not i]
    splits = [f'| {old} | made | {" + ".join(PARTS[old])} | {m} | {o} |' for old, m, o, _ in PAIRS]
    write(OUT + 'ticket-map-final.md',
          '# Ticket map, final (2026-12-27)\n\n## 1. Tickets with an issue\n'
          f'| Key on GitHub (commit {BASE}) | Final key | Issue | Final title |\n|---|---|---|---|\n' + '\n'.join(rows)
          + '\n\n## 2. Tickets with no issue\n| Final key | Title | Size |\n|---|---|---|\n' + '\n'.join(free)
          + f'\n\n## 3. Removed\n| Old key | Issue | New issue title |\n|---|---|---|\n| E7-T2 | #364 | `{REMOVED_TITLE}` |\n'
          + '\n## 4. Splits\n| Before the split | Result | Parts | Main (keeps file and issue) | New part |\n|---|---|---|---|---|\n'
          + '\n'.join(splits) + '\n')
    print(f'ticket-map-final.md: {len(rows)} with issue, {len(free)} without -> {OUT}ticket-map-final.md')


if args.final_map:
    final_map()
    sys.exit()
if glob.glob(E + 'E8-*/tickets/E8-T27-*'):
    sys.exit('E8-T27 exists: already applied, refusing to run')

# ---- files in scope
paths = [f for f in glob.glob(E + '**/*.md', recursive=True) if '/_v2/' not in f and not f.endswith('/ticket-renumber.md')]
paths += [f for x in ('md', 'mmd', 'py', 'svg') for f in glob.glob(C + 'arch/**/*.' + x, recursive=True)]
paths.append(C + 'state.md')
S = {f: read(f) for f in sorted(paths)}
ORIG = dict(S)
rel = lambda f: os.path.relpath(f, C)
TICKET = {getfm(S[f], 'key'): f for f in S if '/tickets/' in f}
assert len(TICKET) == TOTAL - 9, len(TICKET)
assert set(SPLIT) <= set(TICKET)
ISSUE_FILE = {getfm(S[f], 'issue')['number']: os.path.basename(f)[len(k):] for k, f in TICKET.items() if getfm(S[f], 'issue')}
TITLES_OF = {k: getfm(S[f], 'title') for k, f in TICKET.items()}
frozen = lambda f: bool(re.match(r'epic/E[01]-', rel(f)) or rel(f).startswith('epic/E2-') and '/tickets/E2-T1-' in f)


def final(text):
    """Placeholder for text that already holds final keys, so the mapping pass does not touch it."""
    return re.sub(r'(E\d)-T(\d+)', '\\1\x00\\2\x00', text)


def unfinal(s):
    return re.sub('\x00(\\d+)\x00', r'-T\1', s)


def sub(name, old, new):
    """Exact replacement; `old` is today's text, `new` holds final keys."""
    f, = [f for f in S if rel(f) == name]
    assert S[f].count(old) == 1, f'{name}: {old!r} found {S[f].count(old)} times'
    S[f] = S[f].replace(old, final(new))


def after_line(name, start, new_lines, keep=None):
    """Replace (or follow) the one list line that starts with `start`."""
    f, = [f for f in S if rel(f) == name]
    hit = [l for l in S[f].split('\n') if l.startswith(start)]
    assert len(hit) == 1, (name, start, hit)
    S[f] = S[f].replace(hit[0] + '\n', (hit[0] + '\n' if keep else '') + final('\n'.join(new_lines)) + '\n')


# ---- f. epic scope lists and counts (on today's text)
E5F, E7F, E8F = ('epic/E5-evaluation-llmops/epic.md', 'epic/E7-infra-and-delivery/epic.md', 'epic/E8-observability/epic.md')
sub(E5F, '12 tickets,', '13 tickets,')
after_line(E7F, '- E7-T6 ', ['- E7-T7 all IAM roles, security groups and log groups of `core`'], keep=True)
after_line(E7F, '- E7-T9 ', ['- E7-T10 both ALBs, listeners and rules in `core`', '- E7-T11 Terraform `app`'])
after_line(E7F, '- E7-T11 ', ['- E7-T14 Cognito demo users and the release manifest'], keep=True)
after_line(E7F, '- E7-T18 ', ['- E7-T22 the smoke check step and the live rollback drill'], keep=True)
after_line(E8F, '- E8-T9 ', ['- E8-T10 prod destroy guard and drift'], keep=True)
after_line(E8F, '- E8-T11 ', ['- E8-T13 prod secrets, roles, jobs and the `schema-check` schedule'], keep=True)
after_line(E8F, '- E8-T18 ', ['- E8-T20 `ops-prod`: ops jobs and the workflow', '- E8-T21 the first prod deploy (runbook and real run)'])
after_line(E8F, '- E8-T22 ', ['- E8-T25 load test with a stub OpenAI', '- E8-T26 rollback drill (launch gate)'])
for old, new in [('| Evaluation and LLMOps | 12 |', '| Evaluation and LLMOps | 13 |'),
                 ('| Infra and delivery | 20 |', '| Infra and delivery | 24 |'),
                 ('| Observability and production | 23 |', '| Observability and production | 27 |'),
                 ('11 new ticket files', '20 new ticket files'), ('121 in total', '130 in total'),
                 ('9 epics, 121 tickets', '9 epics, 130 tickets')]:
    sub('epic/README.md', old, new)
sub('epic/plan.md', '121 tickets', '130 tickets')

# ---- a. mapping: ranges and short forms first, then single keys
TOK = re.compile(r'(?:(?<![A-Za-z0-9_-])|(?<=T\d-)|(?<=T\d\d-))(?:E(\d)-T(\d+)(?!\d)|T(\d+)(?![A-Za-z0-9_]))')
RANGE = re.compile(r'\s*(\.\.|…|–|-)\s*|\s+(to|through)\s+')
LIST = re.compile(r'[\s,;/&+`]*(and|or)?[\s`]*')
URL = re.compile(r'(https?://[^\s)\]"<]+)')
SHORT, MENTIONS = [], []


def new_keys(k):
    return PARTS.get(k) or [KEYS.get(k, k)]


def map_line(line, folder, where):
    """Return (mapped line, split keys that were mapped to their main part)."""
    if re.match(r'(branch|pr|issue):', line):
        return line, []
    urls = [m.span() for m in URL.finditer(line)]
    toks, prev = [], None
    for m in TOK.finditer(line):
        if any(a <= m.start() < b for a, b in urls):
            continue
        if m[1]:
            ep, n = m[1], int(m[2])
        else:
            gap = line[prev[0].end():m.start()] if prev else None
            chained = prev and (RANGE.fullmatch(gap) or LIST.fullmatch(gap))
            ep, n = (prev[1] if chained else folder), int(m[3])
        prev = (m, ep, n)
        toks.append(prev)
    edits, split, interesting, i = [], [], False, 0
    render = lambda m, k: k if m[1] else k.split('-')[1]
    while i < len(toks):
        m, ep, n = toks[i]
        nx = toks[i + 1] if i + 1 < len(toks) else None
        if nx and ep and nx[1] == ep and nx[2] > n and RANGE.fullmatch(line[m.end():nx[0].start()]):
            interesting = True
            old = [f'E{ep}-T{x}' for x in range(n, nx[2] + 1)]
            new = sorted({k for o in old for k in new_keys(o)}, key=num)
            if new != old:
                a, b = num(new[0])[1], num(new[-1])[1]
                assert [num(k)[1] for k in new] == list(range(a, b + 1)), (where, new)
                edits += [(m.span(), render(m, new[0])), (nx[0].span(), render(nx[0], new[-1]))]
            i += 2
            continue
        interesting |= not m[1]
        if ep:
            key = f'E{ep}-T{n}'
            if KEYS.get(key, key) != key:
                edits.append((m.span(), render(m, KEYS[key])))
            if key in SPLIT:
                split.append(key)
        i += 1
    out = line
    for (a, b), k in reversed(edits):
        out = out[:a] + final(k if k.startswith('E') else '\x01' + k) + out[b:]
    out = out.replace('\x01', '')
    if interesting:
        SHORT.append((where, line, unfinal(out)))
    return out, split


V2 = E + 'v2-ticket-map.md'
for f in S:
    folder = (re.search(r'/epic/E(\d)-', f) or [None, None])[1]
    lines = S[f].split('\n')
    head = lines.index('---', 1) if frozen(f) else -1
    for i, l in enumerate(lines):
        assert not re.search(r'E[578]-T\d+/\d\d', l), f'{rel(f)}:{i + 1} "/NN" short form'
        if i <= head:
            continue
        where = f'{rel(f)}:{i + 1}'
        if f == V2:  # only the target column changes
            c = l.split(' | ')
            if l.startswith('| ') and len(c) >= 6:
                c[4], sp = map_line(c[4], folder, where)
                lines[i] = ' | '.join(c)
            else:
                sp = []
        else:
            lines[i], sp = map_line(l, folder, where)
        if sp:
            MENTIONS.append((f, i, sp))
    S[f] = unfinal('\n'.join(lines))

# ---- b. ticket files: key, depends_on, updated, new names
DEPSPEC = {c[0]: c[1] for c in (cells(l) for l in section(SPLIT_MAP, 2).split('\n') if l.startswith('| E'))}
assert NEWKEYS <= set(DEPSPEC), NEWKEYS - set(DEPSPEC)
TODAY_OF = {v: k for k, v in KEYS.items()}
MAIN_OF = {o: m for _, m, o, _ in PAIRS}
# split-map leaves the choice open ("what C1, C3 and C5 need"): the data and retrieval deps of E5-T10, without E5-T9
MANUAL = {'E5-T11': ['E5-T10', 'E1-T7', 'E1-T8', 'E4-T10']}


def deps_for(key, mapped):
    if key in MANUAL:
        return MANUAL[key]
    spec = DEPSPEC.get(key)
    if spec is None:
        return mapped
    named = re.findall(r'E\d-T\d+', spec.split('(')[0])
    if 'in place of' in spec:
        new, old = named
        assert old in mapped, (key, old, mapped)
        return [new if d == old else d for d in mapped]
    if spec.startswith("today's list"):
        return mapped + [d for d in named if d not in mapped]
    return named


DIRS = {os.path.basename(d)[:2]: os.path.basename(d) for d in glob.glob(E + 'E[0-8]-*')}
out, NEWPATH, FROZEN_BODY = {}, {}, []
for f, s in S.items():
    target = f
    if '/tickets/' in f:
        old = getfm(ORIG[f], 'key')
        if frozen(f):
            if s != ORIG[f]:
                FROZEN_BODY.append(rel(f))
        else:
            key = KEYS.get(old, old)
            target = f'{E}{DIRS[key[:2]]}/tickets/{key}{os.path.basename(f)[len(old):]}'
            deps = getfm(s, 'depends_on')
            want = deps_for(key, deps)
            s = setfm(s, key=key, epic=key[:2], **({'depends_on': want} if want != deps else {}))
    elif frozen(f) and s != ORIG[f]:
        FROZEN_BODY.append(rel(f))
    if s != ORIG[f] and not frozen(f) and re.match(r'---\n(?:(?!---\n).*\n)*?updated: ', s):
        s = setfm(s, updated=TODAY)
    assert target not in out, target
    out[target], NEWPATH[f] = s, target

# ---- c. stubs
STUB = {
    'E5-T11': ('Add the per-tenant exact-scan check, the C3 run and the C5 arm', 'per-tenant-exact-scan-and-c5-arm'),
    'E7-T7': ('Terraform core: IAM roles, security groups and log groups', 'terraform-core-iam-and-log-groups'),
    'E7-T10': ('Terraform core: both ALBs, listeners and rules', 'terraform-core-albs'),
    'E7-T14': ('Add the Cognito demo users and the release manifest', 'demo-users-and-release-manifest'),
    'E7-T22': ('Add the smoke check step and the live rollback drill', 'smoke-check-and-rollback-drill'),
    'E8-T10': ('Add the prod destroy guard and drift check', 'prod-destroy-guard-and-drift'),
    'E8-T13': ('Terraform prod core: secrets, roles, jobs and the schema-check schedule', 'terraform-prod-secrets-roles-jobs'),
    'E8-T21': ('Run the first prod deploy from a runbook', 'first-prod-deploy'),
    'E8-T26': ('Run the rollback drill (launch gate)', 'rollback-drill'),
}
assert set(STUB) == NEWKEYS
BYKEY = {getfm(s, 'key'): s for f, s in out.items() if '/tickets/' in f}
CONTENT = {p[2]: p[3] for p in PAIRS}
for key, (title, slug) in STUB.items():
    meta = {'key': key, 'title': title, 'epic': key[:2], 'repo': 'FinAdvisor', 'size': 'M', 'status': 'todo',
            'depends_on': deps_for(key, []), 'arch_refs': getfm(BYKEY[MAIN_OF[key]], 'arch_refs'),
            'issue': None, 'branch': None, 'pr': None, 'updated': TODAY}
    target = f'{E}{DIRS[key[:2]]}/tickets/{key}-{slug}.md'
    assert target not in out
    out[target] = ('---\n' + ''.join(f'{k}: {json.dumps(v)}\n' for k, v in meta.items()) + '---\n## Summary\n'
                   + f'Part of the split of the ticket {MAIN_OF[key]}: {CONTENT[key]}.\n')

# ---- h. self-checks, all before the first write
T = {}
for f, s in out.items():
    if '/tickets/' in f:
        k = getfm(s, 'key')
        assert k not in T, 'duplicate key ' + k
        assert os.path.basename(f).startswith(k + '-'), (f, k)
        T[k] = (f, getfm(s, 'depends_on'), getfm(s, 'issue'))
assert len(T) == TOTAL, len(T)
unknown = []
for f, s in out.items():
    for i, l in enumerate(s.split('\n'), 1):
        if f == V2:
            c = l.split(' | ')
            l = c[4] if len(c) >= 6 else ''
        unknown += [f'{rel(f)}:{i} {k}' for k in re.findall(r'(?<![A-Za-z0-9_-])E\d-T\d+(?!\d)', URL.sub('', l)) if k not in T]
assert not unknown, unknown
higher = [(k, d) for k, (_, deps, _) in T.items() if num(k)[0] >= 2 for d in deps if d not in T or num(d) > num(k)]
assert not higher, higher
now_issue = {i['number']: os.path.basename(f)[len(k):] for k, (f, _, i) in T.items() if i}
assert now_issue == ISSUE_FILE, 'an issue moved to another file'

# ---- write
for f in S:
    if f not in out:
        os.remove(f)
for f, s in out.items():
    if ORIG.get(f) != s:
        write(f, s)

# ---- e. ticket-renumber.md: direct table BASE -> final
rn = E + 'ticket-renumber.md'
text = read(rn)
head, mark, _ = text.partition('## 2026-12-27 v3.3\n')
assert mark
now, base = now_tickets(), base_tickets()
rows = []
for b, i in sorted(base, key=lambda x: num(x[0])):
    if b == 'E7-T2':
        rows.append(f'| E7-T2 | removed | #{i} | {REMOVED_TITLE.replace("[Removed] ", "")} |')
        continue
    a = to_final(b)
    assert a in now and now[a][2] == i, (b, a, i)
    if a != b:
        rows.append(f"| {b} | {a} | {'#%d' % i if i else 'none yet'} | {now[a][0]} |")
have = {to_final(b) for b, _ in base if b != 'E7-T2'}
rows += [f'| new | {k} | none yet | {now[k][0]} |' for k in sorted(set(now) - have, key=num)]
write(rn, head + mark + f'\nBefore = key at commit {BASE} (the key on GitHub). Keys not listed did not change.\n\n'
      '| Before | After | Issue | Title |\n|---|---|---|---|\n' + '\n'.join(rows) + '\n\nE7-T2 (#364) is removed.\n')

# ---- d. split-mentions.md (line numbers of the written files)
rows = []
for f, i, keys in MENTIONS:
    for k in dict.fromkeys(keys):
        _, m, o, _ = SPLIT[k]
        if f == TICKET[k]:
            continue
        t = out[NEWPATH[f]].split('\n')[i]  # line-for-line edits only, so the index still holds
        rows.append(f"{rel(NEWPATH[f])}:{i + 1} | {t.strip().replace('|', chr(92) + '|')} | {m} | {o}")
write(OUT + 'split-mentions.md', f'# Split mentions ({len(rows)}). Each was mapped to the main key; correct those that mean the other part.\n'
      '# file:line (after) | text | main key | other part key\n' + '\n'.join(rows) + '\n')
final_map()

print(f'SHORT FORMS AND RANGES ({len(SHORT)} lines)')
for w, a, b in SHORT:
    # only the changed span is long enough to matter; cut long lines around it
    p = next((j for j, (x, y) in enumerate(zip(a, b)) if x != y), None)
    if p is None:
        p = (re.search(r'\bT\d+|\.\.', a) or re.match('', a)).start()
    a = unfinal(a)
    print(f'{"CHANGED" if a != b else "same"} {w}\n  - {a[max(0, p - 60):p + 90]}\n  + {b[max(0, p - 60):p + 90]}')
print('E0/E1/E2-T1 bodies changed:', FROZEN_BODY or 'none')
print(f'split mentions: {len(rows)}')
print('ALL ASSERTS OK')
