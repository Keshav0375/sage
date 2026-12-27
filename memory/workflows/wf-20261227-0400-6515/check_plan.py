#!/usr/bin/env python3
"""Check finadvisor epic files (default, read only). --write regenerates plan.md tables, critical path row and publish-diff.md."""
import glob, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.abspath(HERE + '/../../..')
D = 'context/finadvisor/epic/'
E, ARCH, DIFF, B = R + '/' + D, R + '/context/finadvisor/arch/', HERE + '/publish-diff.md', '3e3459d'
BAN = r'ollama|llm/local|LOCAL_DISABLED|qwen|local llm|local model|voyage|anthropic|claude|sonnet|haiku|opus|cache_control|bedrock|rerank-3|search_result|INSUFFICIENT_CONTEXT>>|S-C1|S-V1'
# a hit is fine when the line removes or replaces the item, or is a done-ticket table row
ALLOWED = r'(?i)remov|replac|obsolete|^\| E\d-T\d+ \|.*\| done \|$'
LANES = ['L-FOUND', 'L-RAG', 'L-GATEWAY', 'L-UI', 'L-DATA', 'L-EVAL', 'L-SAFE', 'L-INFRA', 'L-OBS']


def read(f):
    with open(f, encoding='utf-8') as h:
        return h.read()


def fm(text):
    if not text.startswith('---'):
        return {}
    out = {}
    for line in text.split('---')[1].strip().split('\n'):
        k, _, v = line.partition(': ')
        try:
            out[k] = json.loads(v)
        except ValueError:
            out[k] = v
    return out


def body(text):
    return text.split('---', 2)[2] if text.startswith('---') else text


def num(key):
    return tuple(map(int, re.findall(r'\d+', key)))


def esc(s):
    return s.replace('|', '\\|')


def git(*a):
    return subprocess.run(['git', '-C', R, *a], capture_output=True, text=True, check=True).stdout


# base key -> current key: both tables of epic/ticket-renumber.md, joined; base commit B has the old keys
FIRST, SECOND = read(E + 'ticket-renumber.md').split('## 2026-12-27 v3.3')
ROW = r'(?m)^\| (E\d-T\d+) \| (E\d-T\d+) \|'
K1, K2 = dict(re.findall(ROW, FIRST)), dict(re.findall(ROW, SECOND))
KEYS = {k: K2.get(K1.get(k, k), K1.get(k, k)) for k in set(K1) | set(K2)}
REMOVED = {D + 'E7-infra-and-delivery/tickets/E7-T2-spike-s-k1-kong-sse-plugins.md'}
# dependencies on a later number or epic that sit in done tickets (fixed numbers)
KNOWN = {('E1-T4', 'E1-T12'), ('E1-T8', 'E5-T3')}
DIRS = {os.path.basename(d)[:2]: os.path.basename(d) for d in glob.glob(E + 'E[0-8]-*')}


def new_path(f):
    m = re.match(re.escape(D) + r'E\d-[^/]+/tickets/(E\d-T\d+)(-.*)$', f)
    if not m or m[1] not in KEYS:
        return f
    k = KEYS[m[1]]
    return f'{D}{DIRS[k[:2]]}/tickets/{k}{m[2]}'


T = {}
for f in glob.glob(E + 'E[0-8]-*/tickets/*.md'):
    t = fm(read(f))
    assert t['key'] not in T, 'duplicate key ' + t['key']
    T[t['key']] = t
EPICS = glob.glob(E + 'E[0-8]-*/epic.md')
MISSING = [f'{k}->{d}' for k, t in T.items() for d in t['depends_on'] if d not in T]


def critical(remaining):
    memo = {}

    def go(k, stack=()):
        if k in stack:
            raise ValueError('cycle: ' + ' -> '.join(stack + (k,)))
        if k not in memo:
            t = T[k]
            w = 0 if remaining and t['status'] == 'done' else {'S': .5, 'M': 1}.get(t['size'], 0)
            deps = [go(d, stack + (k,)) for d in t['depends_on'] if d in T]
            best = max(deps, key=lambda x: (x[0], len(x[1])), default=(0, []))
            memo[k] = (best[0] + w, best[1] + [k])
        return memo[k]

    return max((go(k) for k in sorted(T, key=num)), key=lambda x: (x[0], len(x[1])))


def path_row():
    tw, tc = critical(False)
    rw, rc = critical(True)
    ro = [k for k in rc if T[k]['status'] != 'done']
    return (f"| v3.3 | {tw} days, {len(tc)} tickets on the chain | {rw} days ({len(ro)} open tickets) | "
            f"{' -> '.join(ro)} (full total chain: {' -> '.join(tc)}) |")


def files():
    new = git('ls-files', '--others', '--exclude-standard', D).split()
    base = {new_path(f): f for f in git('ls-tree', '-r', '--name-only', B, D).split()}  # path now -> path in B
    gone = {f for n, f in base.items() if n != f} - set(base)
    diff = git('diff', '--no-renames', '--name-only', B, '--', D).split()
    changed = sorted((set(diff + new) | {n for n, f in base.items() if n != f}) - gone)
    return changed, base


def publish_diff():
    changed, base = files()
    rows, new, deps = [], [], []
    for f in changed:
        o = git('show', f'{B}:{base[f]}') if f in base else ''
        c = read(R + '/' + f) if os.path.exists(R + '/' + f) else ''
        m, om = fm(c), fm(o)
        key = (m or om).get('key', '-')
        issue = ((m or om).get('issue') or {}).get('number', '-')
        rows.append(f"| {key} | {issue} | {esc(om.get('title', '-'))} | {esc(m.get('title', '-')) if c else 'close (file deleted)'} | "
                    f"{'yes' if body(o) != body(c) else 'no'} | {f} |")
        if f not in base and '/tickets/' in f:
            new.append(f"- {key}: {m['title']} (size {m['size']}, depends on {', '.join(m['depends_on']) or '-'}; {f})")
        if o and c and om.get('depends_on') != m.get('depends_on'):
            deps.append(f"- {key}{' (epic)' if f.endswith('epic.md') else ''}: {om.get('depends_on')} -> {m.get('depends_on')}")
    return (f"# Publish diff: v3.3 against {B}\n\n| Key | Issue | Old title | New title | Body changed | File |\n"
            "|---|---|---|---|---|---|\n" + '\n'.join(rows)
            + "\n\n## New tickets (no issue yet)\n\n" + '\n'.join(sorted(new))
            + "\n\n## depends_on changes\n\n" + '\n'.join(deps) + '\n')


def write():
    p = read(E + 'plan.md')
    a, b = p.index('## 3. Tickets by lane'), p.index('**First slice')
    head = p[a:p.index('### E0', a)]
    out = head
    for i, lane in enumerate(LANES):
        out += f'### E{i} {lane}\n| Key | Title | Size | Depends on | Slice 1 |\n|---|---|---|---|---|\n'
        for k in sorted((k for k in T if num(k)[0] == i), key=num):
            t = T[k]
            s = 'done' if t['status'] == 'done' else 'yes' if i == 2 else ''
            out += f"| {k} | {esc(t['title'])} | {t['size']} | {', '.join(t['depends_on']) or '-'} | {s} |\n"
        out += '\n'
    p, n = re.subn(r'(?m)^\| v3(\.[123])? \| \d.*$', lambda _: path_row(), p[:a] + out + p[b:])
    assert n == 1, 'critical path row not found'
    with open(E + 'plan.md', 'w', encoding='utf-8') as h:
        h.write(p)
    # after plan.md, so plan.md's own row is current
    with open(DIFF, 'w', encoding='utf-8') as h:
        h.write(publish_diff())


def anchors(path, cache={}):
    if path not in cache:
        found, seen, fence = set(), {}, False
        for line in read(path).split('\n'):
            if line.lstrip().startswith('```'):
                fence = not fence
            if fence:
                continue
            found.update(re.findall(r'<a (?:id|name)="([^"]+)"', line))
            h = re.match(r'#{1,6} +(.*)', line)
            if h:
                text = re.sub(r'<[^>]+>|\[([^\]]*)\]\([^)]*\)', lambda m: m[1] or '', h[1].strip())
                slug = re.sub(r'[^\w\- ]', '', text.lower()).replace(' ', '-')
                n = seen.get(slug, 0)
                seen[slug] = n + 1
                found.add(f'{slug}-{n}' if n else slug)
        cache[path] = found
    return cache[path]


def check():
    results = []

    def report(name, bad, info=''):
        results.append(not bad)
        print(f"{'FAIL' if bad else 'OK  '} {name} {info}".rstrip())
        for x in bad:
            print('     ' + x)

    plan = read(E + 'plan.md')
    got = {}
    for line in plan[plan.index('## 3.'):plan.index('**First slice')].split('\n'):
        if re.match(r'\| E[2-8]-T', line):
            c = [x.strip() for x in re.split(r'(?<!\\)\|', line)[1:-1]]
            got[c[0]] = (c[1].replace('\\|', '|'), c[2], [] if c[3] == '-' else c[3].split(', '))
    want = {k: (t['title'], t['size'], t['depends_on']) for k, t in T.items() if num(k)[0] >= 2}
    report('plan tables E2-E8 = frontmatter',
           [f'{k}: plan {got.get(k)} file {want.get(k)}' for k in sorted(set(got) | set(want), key=num) if got.get(k) != want.get(k)],
           f'({len(want)} tickets)')
    report('counts', [] if len(T) == 130 and len(EPICS) == 9 else ['expected 9 epics, 130 tickets'],
           f'({len(EPICS)} epics, {len(T)} tickets)')
    report('no missing dep', MISSING)
    report('number = build order E2-E8', [f'{k} waits on {d}' for k, t in T.items() if num(k)[0] >= 2 for d in t['depends_on'] if num(d) > num(k)])
    later = [(k, d) for k, t in T.items() for d in t['depends_on'] if num(d)[0] > num(k)[0] or (num(k)[0] >= 2 and num(d) > num(k))
             or (num(k)[0] < 2 and num(d) > num(k))]
    for k, d in sorted(set(later) & KNOWN):
        print(f'     allowed (done ticket): {k} waits on {d}')
    report('no dependency on a later number or epic', [f'{k} waits on {d}' for k, d in later if (k, d) not in KNOWN])
    deps = {fm(read(f))['key']: fm(read(f))['depends_on'] for f in EPICS}
    seen = set()
    while ready := {k for k in deps if k not in seen and set(deps[k]) <= seen}:
        seen |= ready
    report('epic depends_on: no cycle, no later epic',
           [f'{k}: {v}' for k, v in deps.items() if k not in seen or any(num(d) >= num(k) for d in v)])
    try:
        row = path_row()
        report('no cycle', [])
        report('critical path row', [] if row in plan.split('\n') else ['plan.md should have: ' + row], row.split(' (full')[0])
    except ValueError as e:
        report('no cycle', [str(e)])

    bad, n = [], 0
    for f in sorted(glob.glob(E + 'E[2-8]-*/tickets/*.md') + glob.glob(E + 'E[2-8]-*/epic.md')):
        for ref in fm(read(f)).get('arch_refs') or []:
            n += 1
            path, _, anchor = ref.partition('#')
            if not os.path.isfile(ARCH + path) or (anchor and anchor not in anchors(ARCH + path)):
                bad.append(f'{os.path.relpath(f, E)}: {ref}')
    report('arch_refs anchors E2-E8', bad, f'({n} refs)')

    hits = [(i, l) for i, l in enumerate(plan.split('\n'), 1) if re.search('(?i)' + BAN, l)]
    for i, l in hits:
        print(f"     hit plan.md:{i} [{'allowed' if re.search(ALLOWED, l) else 'NOT ALLOWED'}] {l[:90]}")
    report('banned words in plan.md', [f'plan.md:{i}' for i, l in hits if not re.search(ALLOWED, l)], f'({len(hits)} hits)')

    old = r'LLM_MONTHLY_HARD_STOP|answer_cache|RRF order|700 ms|30 candidates|hard stop'
    for f in sorted(glob.glob(E + 'E[2-8]-*/tickets/*.md') + glob.glob(E + 'E[2-8]-*/epic.md')):
        for i, l in enumerate(read(f).split('\n'), 1):
            if re.search(old, l):
                print(f'     read this: {os.path.relpath(f, E)}:{i} {l[:140]}')

    changed, base = files()
    text = read(DIFF)
    listed = sorted(re.findall(r'(?m)^\|.*\| (context/\S+) \|$', text))
    report('publish-diff rows = git diff + untracked',
           [f'missing row: {f}' for f in changed if f not in listed] + [f'extra row: {f}' for f in listed if f not in changed],
           f'({len(listed)} rows)')
    report('publish-diff content current', [] if text == publish_diff() else ['stale: run --write'])

    bad = []
    for f in sorted(x for x in set(changed) | set(base) if re.search(r'/E[0-8]-[^/]+/(epic\.md|tickets/[^/]+\.md)$', x)):
        if f in REMOVED and not os.path.exists(R + '/' + f):
            continue
        if not os.path.exists(R + '/' + f):
            bad.append(f'{f}: deleted or renamed')
            continue
        m = fm(read(R + '/' + f))
        if f in base:
            om = fm(git('show', f'{B}:{base[f]}')) if f in changed else m
            om['key'] = KEYS.get(om.get('key'), om.get('key'))
            bad += [f'{f}: {k} {om.get(k)!r} -> {m.get(k)!r}'
                    for k in ('key', 'issue', 'status', 'branch', 'pr') if om.get(k) != m.get(k)]
        elif not (m.get('issue') or {}).get('number') or (m.get('status'), m.get('branch'), m.get('pr')) != ('todo', None, None):
            bad.append(f'{f}: new ticket must have an issue, null branch/pr and status todo')
    report(f'key/issue/status/branch/pr unchanged vs {B}', bad)
    return all(results)


if __name__ == '__main__':
    if '--write' in sys.argv[1:]:
        write()
    sys.exit(0 if check() else 1)
