#!/usr/bin/env python3
"""v3.4 renumber in one pass (map-spec.md). --map: only ticket-map.md + asserts. --root <finadvisor copy>: dry run."""
import argparse, glob, json, os, re, subprocess, sys

N = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(N + '/../../..')
ap = argparse.ArgumentParser()
ap.add_argument('--root')
ap.add_argument('--map', action='store_true')
args = ap.parse_args()
C = os.path.abspath(args.root or REPO + '/context/finadvisor') + '/'
E = C + 'epic/'
OUT = C + '_out/' if args.root else N + '/'
TODAY, BASE, TOTAL = '2026-12-27', '1d753c1', 147
BD = 'context/finadvisor/'
E9DIR = 'E9-end-to-end-demo'


def read(f):
    with open(f, encoding='utf-8') as h:
        return h.read()


def write(f, s):
    os.makedirs(os.path.dirname(f), exist_ok=True)
    with open(f, 'w', encoding='utf-8') as h:
        h.write(s)


def git(*a):
    return subprocess.run(['git', '-C', REPO, *a], capture_output=True, text=True, check=True).stdout


def cells(line):
    return [c.strip() for c in line.strip().strip('|').split('|')]


def num(k):
    return tuple(map(int, re.findall(r'\d+', k)))


SPEC = read(N + '/map-spec.md')


def section(n):
    return SPEC.split(f'\n## {n}.')[1].split('\n## ')[0]


def getfm(text, k):
    return json.loads(re.search(rf'(?m)^{k}: (.*)$', text.split('\n---\n')[0])[1])


def setfm(text, **kv):
    head, body = text.split('\n---\n', 1)
    for k, v in kv.items():
        head, n = re.subn(rf'(?m)^{k}: .*$', lambda _: f'{k}: {json.dumps(v)}', head)
        assert n == 1, k
    return head + '\n---\n' + body


# ---- maps from map-spec
KEYS = {}
for ep, part in re.findall(r'(?m)^- (E\d): (.*)$', section(1)):
    for old, new in re.findall(r'\bT(\d+)->((?:E\d-)?T\d+)', part):
        KEYS[f'{ep}-T{old}'] = new if new[0] == 'E' else f'{ep}-{new}'
assert len(KEYS) == 13 + 5 + 7 + 7 and len(set(KEYS.values())) == len(KEYS), len(KEYS)
NEW = {}
for c in (cells(l) for l in section(2).split('\n') if l.startswith('| E')):
    NEW[c[0]] = {'slug': c[1], 'title': c[2], 'size': c[3], 'deps': re.findall(r'E\d-T\d+', c[4])}
assert len(NEW) == 17, len(NEW)
DEPSPEC = {c[0]: c[1] for c in (cells(l) for l in section(3).split('\n') if l.startswith('| E'))}
TITLES = {c[0]: c[1] for c in (cells(l) for l in section(4).split('\n') if l.startswith('| E'))}
KNOWN = {('E1-T4', 'E1-T12'), ('E1-T8', 'E5-T3')}

# ---- base tickets (commit BASE)
BASET, DIRS = {}, {'E9': E9DIR}
for f in git('ls-tree', '-r', '--name-only', BASE, BD + 'epic/').split():
    if re.search(r'/epic/E\d-[^/]+/tickets/[^/]+\.md$', f):
        t = git('show', f'{BASE}:{f}')
        BASET[getfm(t, 'key')] = (f, t)
        DIRS[getfm(t, 'key')[:2]] = f.split('/')[3]
assert len(BASET) == 130 and set(KEYS) <= set(BASET)


def deps_for(key, mapped):
    spec = DEPSPEC.get(key)
    if spec is None:
        return mapped
    m = re.match(r'mapped list without (E\d-T\d+)', spec)
    if m:
        assert m[1] in mapped, (key, m[1], mapped)
        return [d for d in mapped if d != m[1]]
    return re.findall(r'E\d-T\d+', spec)


def target_table():
    """new key -> (old key or None, issue number, file, title, depends_on)"""
    T = {}
    for old, (f, t) in BASET.items():
        key = KEYS.get(old, old)
        assert key not in T and key not in NEW, 'duplicate ' + key
        path = f'epic/{DIRS[key[:2]]}/tickets/{key}{os.path.basename(f)[len(old):]}'
        T[key] = (old, (getfm(t, 'issue') or {}).get('number'), path, TITLES.get(key, getfm(t, 'title')),
                  deps_for(key, [KEYS.get(d, d) for d in getfm(t, 'depends_on')]))
    for key, v in NEW.items():
        T[key] = (None, None, f'epic/{DIRS[key[:2]]}/tickets/{key}-{v["slug"]}.md', v['title'], deps_for(key, v['deps']))
    return T


def check_map(T):
    assert len(T) == TOTAL, len(T)
    assert set(DEPSPEC) | set(TITLES) <= set(T)
    missing = [(k, d) for k, v in T.items() for d in v[4] if d not in T]
    assert not missing, missing
    later = [(k, d) for k, v in T.items() for d in v[4] if num(d) > num(k) and (k, d) not in KNOWN]
    assert not later, later
    done = set()

    def go(k, stack):
        assert k not in stack, ('cycle', stack + (k,))
        if k not in done:
            for d in T[k][4]:
                go(d, stack + (k,))
            done.add(k)

    for k in T:
        go(k, ())


def change(key, old):
    if old is None:
        return 'new'
    bits = (['moved'] if old != key else []) + (['title'] if key in TITLES else []) + (['depends_on'] if key in DEPSPEC else [])
    before = getfm(BASET[old][1], 'depends_on')
    if key not in DEPSPEC and [KEYS.get(d, d) for d in before] != before:
        bits.append('depends_on mapped')
    return ', '.join(bits) or 'unchanged'


# ---- mapping of one line
TOK = re.compile(r'(?:(?<![A-Za-z0-9_-])|(?<=T\d-)|(?<=T\d\d-))(?:E(\d)-T(\d+)(?!\d)|T(\d+)(?![A-Za-z0-9_]))')
RANGE = re.compile(r'\s*(\.\.|…|–|-)\s*|\s+(to|through)\s+')
LIST = re.compile(r'[\s,;/&+`]*(and|or)?[\s`]*')
URL = re.compile(r'(https?://[^\s)\]"<]+)')
GH = re.compile(r'(?<=Fin-E)([2378])T(\d\d)(?!\d)|(?<=\[E)([2378])T(\d\d)(?=\])')
SHORT = []


def runs(keys):
    out = [[keys[0]]]
    for k in keys[1:]:
        last = out[-1][-1]
        if num(k) == (num(last)[0], num(last)[1] + 1):
            out[-1].append(k)
        else:
            out.append([k])
    return out


def map_line(line, folder, where):
    if re.match(r'(branch|pr|issue):', line):
        return line
    urls = [m.span() for m in URL.finditer(line)]
    toks, prev = [], None
    for m in TOK.finditer(line):
        if any(a <= m.start() < b for a, b in urls):
            continue
        chained = False
        if prev:
            gap = line[prev[0].end():m.start()]
            chained = bool(RANGE.fullmatch(gap) or LIST.fullmatch(gap))
        if m[1]:
            ep, n = int(m[1]), int(m[2])
        else:
            ep, n = (prev[1] if chained else folder), int(m[3])
        prev = (m, ep, n, chained)
        toks.append(prev)
    edits, interesting, i, out_ep = [], False, 0, None
    while i < len(toks):
        m, ep, n, chained = toks[i]
        ctx = out_ep if chained else folder  # the epic a reader gives a short form here
        nx = toks[i + 1] if i + 1 < len(toks) else None
        if nx and ep is not None and nx[1] == ep and nx[2] > n and nx[3] and RANGE.fullmatch(line[m.end():nx[0].start()]):
            sep = line[m.end():nx[0].start()]
            old = [f'E{ep}-T{x}' for x in range(n, nx[2] + 1)]
            new = [KEYS.get(o, o) for o in old]
            groups = runs(new)
            short = not m[1] and num(new[0])[0] == ctx
            if new != old or (not m[1] and not short):
                interesting = True
                parts = []
                for j, g in enumerate(groups):
                    a = f'T{num(g[0])[1]}' if j == 0 and short else g[0]
                    full_end = nx[0][1] and len(groups) == 1
                    b = (f'E{num(g[-1])[0]}-' if full_end else '') + f'T{num(g[-1])[1]}'
                    parts.append(a if len(g) == 1 else a + sep + b)
                edits.append(((m.start(), nx[0].end()), ', '.join(parts)))
            out_ep = num(new[-1])[0]
            i += 2
            continue
        if ep is not None:
            key = f'E{ep}-T{n}'
            new = KEYS.get(key, key)
            if m[1]:
                text = new
            else:
                interesting = True
                text = f'T{num(new)[1]}' if num(new)[0] == ctx else new
            if text != m[0]:
                edits.append((m.span(), text))
            out_ep = num(new)[0]
        i += 1
    out = line
    for (a, b), t in reversed(edits):
        out = out[:a] + t + out[b:]

    def gh(g):
        ep, n = (g[1], g[2]) if g[1] else (g[3], g[4])
        k = f'E{ep}-T{int(n)}'
        a, b = num(KEYS.get(k, k))
        return f'{a}T{b:02d}'

    out = GH.sub(gh, out)
    if out != line and (interesting or GH.search(line)):
        SHORT.append((where, line, out))
    return out


def selfcheck():
    for folder, a, b in [
        (2, 'see T2 and E2-T14', 'see T3 and E2-T15'),
        (7, 'T18, T19', 'E9-T2, E7-T18'),
        (7, '(T19..T24)', '(T18..T23)'),
        (7, 'T18..T24', 'E9-T2, E7-T18..T23'),
        (None, 'E8-T8..T26', 'E8-T8..T20, E9-T7, E8-T21..T24, E9-T11'),
        (None, 'E2-T6..T8', 'E2-T7..T9'),
        (None, 'E3-T2..T5', 'E3-T5, E3-T7..T9'),
        (None, 'E8-T20, T21, T22', 'E8-T20, E9-T7, E8-T21'),
        (None, 'Fin-E2T03 [Fin-E7T18] Fin-E0T16 v2-E8-T26', 'Fin-E2T04 [Fin-E9T02] Fin-E0T16 v2-E8-T26'),
        (None, 'https://x/E2-T2 T2', 'https://x/E2-T2 T2'),
        (3, 'branch: "feat/E3-T6-x"', 'branch: "feat/E3-T6-x"'),
    ]:
        got = map_line(a, folder, 'selfcheck')
        assert got == b, (a, got, b)
    SHORT.clear()


selfcheck()
T = target_table()
check_map(T)

if args.map:
    rows = [f'| {o or "-"} | {k} | {"#%d" % i if i else "-"} | {p} | {change(k, o)} |'
            for k, (o, i, p, _, _) in sorted(T.items(), key=lambda x: num(x[0]))]
    write(OUT + 'ticket-map.md', f'# Ticket map v3.4 (old key at commit {BASE} -> new key)\n\n'
          '| old key | new key | issue number | file | change |\n|---|---|---|---|---|\n' + '\n'.join(rows) + '\n')
    print(f'ticket-map.md: {len(rows)} rows, dependency asserts OK')
    sys.exit()
assert os.path.exists(N + '/ticket-map.md'), 'run --map first'
if os.path.isdir(E + E9DIR):
    sys.exit('E9 folder exists: already applied, refusing to run')

# ---- epic files and state.md (all changes in memory, checked, then written)
paths = [f for f in glob.glob(E + '**/*.md', recursive=True) if '/_v2/' not in f and not f.endswith('/ticket-renumber.md')]
paths.append(C + 'state.md')
S = {f: read(f) for f in sorted(paths)}
ORIG = dict(S)
rel = lambda f: os.path.relpath(f, C)
frozen = lambda f: bool(re.match(r'epic/E[01]-', rel(f)) or '/tickets/E2-T1-' in f)
folder_of = lambda f: int(m[1]) if (m := re.search(r'/epic/E(\d)-', f)) else None
V2 = E + 'v2-ticket-map.md'
FROZEN_BODY = []


def map_text(f, text, only=None):
    folder = folder_of(f)
    lines = text.split('\n')
    head = lines.index('---', 1) if frozen(f) else -1
    for i, l in enumerate(lines):
        if i <= head or (only is not None and l not in only):
            continue
        where = f'{rel(f)}:{i + 1}'
        assert not re.search(r'E[2378]-T\d+/\d', l), where + ' "/NN" short form'
        if f == V2:  # only the target column changes
            c = l.split(' | ')
            if l.startswith('| ') and len(c) >= 6:
                c[4] = map_line(c[4], folder, where)
                lines[i] = ' | '.join(c)
        else:
            lines[i] = map_line(l, folder, where)
    return '\n'.join(lines)


for f in S:
    S[f] = map_text(f, S[f])
    if frozen(f) and S[f] != ORIG[f]:
        FROZEN_BODY.append(rel(f))

out = {}
for f, s in S.items():
    target = f
    if '/tickets/' in f:
        old = getfm(ORIG[f], 'key')
        if not frozen(f):
            key = KEYS.get(old, old)
            target = C + T[key][2]
            kv = {'key': key, 'epic': key[:2]}
            if key in TITLES:
                kv['title'] = TITLES[key]
            if T[key][4] != getfm(s, 'depends_on'):
                kv['depends_on'] = T[key][4]
            s = setfm(s, **kv)
    if f.endswith('/E3-spa/epic.md'):
        s = setfm(s, title='Frontend: React app, separate from the backend')
    if s != ORIG[f] and not frozen(f) and re.match(r'---\n(?:(?!---\n).*\n)*?updated: ', s):
        s = setfm(s, updated=TODAY)
    assert target not in out, target
    out[target] = s


# ---- new tickets and E9 epic
def refs(*old_keys):
    return list(dict.fromkeys(getfm(BASET[k][1], 'arch_refs')[0] for k in old_keys))


DONOR = {'E2-T2': ('E7-T5',), 'E2-T16': ('E2-T9',), 'E3-T2': ('E3-T3',), 'E3-T3': ('E3-T1',), 'E3-T4': ('E3-T1',),
         'E3-T6': ('E3-T2', 'E3-T3'), 'E3-T10': ('E3-T4',), 'E3-T11': ('E8-T2',), 'E3-T12': ('E3-T1',),
         'E9-T1': ('E5-T1', 'E2-T9'), 'E9-T3': ('E8-T2', 'E8-T3'), 'E9-T4': ('E7-T19',), 'E9-T5': ('E7-T21', 'E7-T24'),
         'E9-T6': ('E7-T18',), 'E9-T8': ('E8-T22',), 'E9-T9': ('E8-T23',), 'E9-T10': ('E8-T25',)}
assert set(DONOR) == set(NEW)
for key, v in NEW.items():
    meta = {'key': key, 'title': v['title'], 'epic': key[:2], 'repo': 'FinAdvisor', 'size': v['size'], 'status': 'todo',
            'depends_on': T[key][4], 'arch_refs': refs(*DONOR[key]), 'issue': None, 'branch': None, 'pr': None,
            'updated': TODAY}
    target = C + T[key][2]
    assert target not in out
    out[target] = ('---\n' + ''.join(f'{k}: {json.dumps(x)}\n' for k, x in meta.items()) + '---\n## Summary\n'
                   + v['title'] + '.\n')
meta = {'key': 'E9', 'title': 'End-to-end demo', 'phase': 4, 'phase_name': 'Data platform', 'repo': 'FinAdvisor',
        'status': 'todo', 'depends_on': [f'E{i}' for i in range(9)], 'arch_refs': refs('E7-T18'), 'issue': None,
        'updated': TODAY}
out[E + E9DIR + '/epic.md'] = ('---\n' + ''.join(f'{k}: {json.dumps(x)}\n' for k, x in meta.items())
                               + '---\n## Summary\nRun the whole system end to end, record the demo, then the paid production runs.\n')


# ---- epic scope lists and README
def scope(name, epic):
    f = E + name + '/epic.md'
    s = out[f]
    a = s.index('## Scope')
    b = s.index('\nOut of scope', a)
    lines = s[a:b].split('\n')
    bullet = re.compile(r'- (E\d-T\d+)')
    items = {m[1]: l for l in lines if (m := bullet.match(l))}
    want = sorted((k for k in T if k.startswith(epic + '-')), key=num)
    add = [k for k in want if k in NEW]
    assert {k for k in items if k.startswith(epic + '-')} == set(want) - set(add), (name, set(items) ^ set(want))
    gone = {k for k in items if not k.startswith(epic + '-')}
    for k in add:
        items[k] = f'- {k}{":" if epic == "E2" else ""} {NEW[k]["title"]}'
    res, todo = [], list(want)
    for l in lines:
        m = bullet.match(l)
        if not m:
            res.append(l)
        elif m[1] not in gone:
            while todo and num(todo[0]) <= num(m[1]):
                res.append(items[todo.pop(0)])
    if todo:
        last = max(i for i, l in enumerate(res) if bullet.match(l))
        res[last + 1:last + 1] = [items[k] for k in todo]
    got = [bullet.match(l)[1] for l in res if bullet.match(l)]
    assert got == want, (name, got)
    out[f] = s[:a] + '\n'.join(res) + s[b:]


scope('E2-llm-gateway', 'E2')
scope('E3-spa', 'E3')
scope('E7-infra-and-delivery', 'E7')
scope('E8-observability', 'E8')


def sub(f, old, new):
    assert out[f].count(old) == 1, (f, old, out[f].count(old))
    out[f] = out[f].replace(old, new)


sub(E + 'E2-llm-gateway/epic.md', 'Fourteen tickets,', 'Sixteen tickets,')
R = E + 'README.md'
for old, new in [('| LLM gateway and answer workflow | 14 |', '| LLM gateway and answer workflow | 16 |'),
                 ('| L-UI | SPA | 6 |', '| L-UI | Frontend: React app, separate from the backend | 13 |'),
                 ('| Infra and delivery | 24 |', '| Infra and delivery | 23 |'),
                 ('| Observability and production | 27 |', '| Observability and production | 25 |'),
                 ('Total: 9 epics, 130 tickets.', 'Total: 10 epics, 147 tickets.')]:
    sub(R, old, new)
row, = [l for l in out[R].split('\n') if l.startswith('| E8 |')]
sub(R, row + '\n', row + '\n| E9 | L-DEMO | End-to-end demo | 11 | todo | - |\n')
line, = [l for l in out[R].split('\n') if l.startswith('v3.3 (2026-12-27)')]
sub(R, line + '\n', line + '\nv3.4 (2026-12-27): E2 to E8 are code with unit and integration tests; the end-to-end demo is the last '
    'epic, E9. 10 epics, 147 tickets. Map: [ticket-renumber.md](ticket-renumber.md).\n')

# ---- checks before the first write
got = {}
for f, s in out.items():
    if '/tickets/' in f:
        k = getfm(s, 'key')
        assert k not in got and os.path.basename(f).startswith(k + '-'), (f, k)
        got[k] = (getfm(s, 'issue'), getfm(s, 'depends_on'), getfm(s, 'title'))
assert set(got) == set(T)
for k, (o, i, p, title, deps) in T.items():
    assert (got[k][0] or {}).get('number') == i, ('issue moved', k)
    assert got[k][2] == title, ('title', k, got[k][2], title)
    if o:
        assert got[k][0] == getfm(BASET[o][1], 'issue'), ('issue object', k)
    if k != 'E2-T1' and num(k)[0] >= 2:
        assert got[k][1] == deps, ('deps', k, got[k][1], deps)

# ---- write epic/ and state.md
for f in S:
    if f not in out:
        os.remove(f)
for f, s in out.items():
    if ORIG.get(f) != s:
        write(f, s)

# ---- arch: only lines that also exist unchanged at BASE; read and write one file at a time
ARCH_READ, n_arch = [], 0
for f in sorted(f for x in ('md', 'mmd', 'py', 'svg') for f in glob.glob(C + 'arch/**/*.' + x, recursive=True)):
    if '/history/' in f or f.endswith('/deep-dive/17-frontend.md'):
        continue
    try:
        base = set(git('show', f'{BASE}:{BD}{rel(f)}').split('\n'))
    except subprocess.CalledProcessError:
        base = set()
    text = read(f)
    new = map_text(f, text, only=base)
    if new != text:
        write(f, new)
        n_arch += 1
    ARCH_READ += [f'{rel(f)}:{i} | {l.strip()}' for i, l in enumerate(text.split('\n'), 1)
                  if l not in base and re.search(r'E[2378]-T\d|E[2378]T\d\d', l)]
write(OUT + 'arch-lines-to-read.md', f'# Arch lines not in commit {BASE} that name an E2/E3/E7/E8 key ({len(ARCH_READ)}); not changed.\n\n'
      + '\n'.join(ARCH_READ) + '\n')

# ---- ticket-renumber.md
rn = E + 'ticket-renumber.md'
text = read(rn)
assert '## 2026-12-27 v3.4' not in text
rows = [f'| {o} | {k} | {"#%d" % i if i else "none yet"} | {title} |'
        for k, (o, i, _, title, _) in sorted(T.items(), key=lambda x: num(x[1][0] or x[0])) if o and o != k]
rows += [f'| new | {k} | none yet | {NEW[k]["title"]} |' for k in sorted(NEW, key=num)]
write(rn, text.rstrip('\n') + f'\n\n## 2026-12-27 v3.4\n\nBefore = key at commit {BASE}. Keys not listed did not change.\n\n'
      '| Before | After | Issue | Title |\n|---|---|---|---|\n' + '\n'.join(rows) + '\n')

print(f'tickets {len(got)}; epic/state files written {sum(ORIG.get(f) != s for f, s in out.items())}; '
      f'removed/renamed {sum(f not in out for f in S)}; arch files changed {n_arch}; arch lines to read {len(ARCH_READ)}')
print(f'SHORT FORMS AND RANGES ({len(SHORT)} lines)')
for w, a, b in SHORT:
    p = next((j for j, (x, y) in enumerate(zip(a, b)) if x != y), 0)
    print(f'{w}\n  - {a[max(0, p - 70):p + 80]}\n  + {b[max(0, p - 70):p + 100]}')
print('E0/E1/E2-T1 bodies changed:', FROZEN_BODY or 'none')
