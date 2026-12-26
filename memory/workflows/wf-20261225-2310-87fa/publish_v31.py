#!/usr/bin/env python3
"""Publish FinAdvisor v3.1 epics/tickets to issues and board #7 (rules: publish-rulings.md).

  publish_v31.py                      dry run (default): GitHub reads only, writes publish-dryrun.md
  publish_v31.py --write [--limit N]  phase B: at most N issue creates/edits this run; rerun to continue
"""
import argparse, difflib, functools, json, os, re, subprocess, sys, tempfile, time

W = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(W + '/../../..')
EPICDIR = 'context/finadvisor/epic'
OWNER, REPO, BOARD, OLD = 'Keshav0375', 'Keshav0375/FinAdvisor', '7', 'c9e7d7c'
SAGE = 'https://github.com/Keshav0375/sage/blob/main/'
PARENT = 355
NEW_KEYS = []
UPDATES = {355, 375, 382, 376, 383, 378, 473, 474, 416, 43, 367, 368}
DROPPED = 377  # E2-T7: file deleted; closed by close377.py
EST = {'S': 2, 'M': 3, 'L': 5}
BEFORE, LOG, REPORT = W + '/issues-before.json', W + '/publish-log.jsonl', W + '/publish-dryrun.md'
INPUT = W + '/publish-diff-input.md'
SENSITIVE = {
    'email': r'[\w.+-]+@[\w-]+\.[A-Za-z]{2,}',
    'key-like': r'\b(sk-[A-Za-z0-9_-]{16,}|pa-[A-Za-z0-9_-]{20,}|AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{30,}'
                r'|github_pat_\w{30,}|xox[abp]-[\w-]{10,}|eyJ[\w-]{20,}\.[\w-]{10,}\.[\w-]{10,})|-----BEGIN [A-Z ]*PRIVATE KEY',
    'attribution': r'(?i)co-authored-by|generated (with|by) \[?claude|noreply@anthropic',
}
writes = False  # set by --write; gh_write refuses otherwise


def run(*a, ok=True):
    p = subprocess.run(a, capture_output=True, text=True, cwd=ROOT)
    if ok and p.returncode:
        raise RuntimeError(f"{' '.join(a)}\n{p.stderr.strip()}")
    return p.stdout


def gh(*a):
    return run('gh', *a)


def gh_write(*a):
    assert writes, 'write attempted in dry run: ' + ' '.join(a)
    for wait in (60, 120, 300, None):
        time.sleep(1.5)
        try:
            return gh(*a)
        except RuntimeError as e:
            if wait is None or not re.search(r'(?i)secondary rate|abuse detection|submitted too quickly', str(e)):
                raise
            print(f'rate limited, waiting {wait}s', flush=True)
            time.sleep(wait)


def log(**row):
    with open(LOG, 'a') as h:
        h.write(json.dumps(dict(row, at=time.strftime('%FT%T'))) + '\n')


def logged():
    if not os.path.exists(LOG):
        return set()
    return {(r['key'], r['action']) for r in map(json.loads, open(LOG)) if r.get('ok')}


# ---- files (commit=None is the worktree) ----
@functools.lru_cache(None)
def tree(commit):
    if commit:
        names = run('git', 'ls-tree', '-r', '--name-only', commit, EPICDIR).split()
    else:
        names = run('git', 'ls-files', '--cached', '--others', '--exclude-standard', EPICDIR).split()
    return tuple(n for n in names if re.search(r'/E\d+-[^/]+/(epic\.md|tickets/[^/]+\.md)$', n) and '/_' not in n
                 and (commit or os.path.exists(f'{ROOT}/{n}')))


@functools.lru_cache(None)
def read_old(commit, path):
    return run('git', 'show', f'{commit}:{path}')


def read(commit, path):
    if commit:
        return read_old(commit, path)
    with open(f'{ROOT}/{path}', encoding='utf-8') as h:
        return h.read()


def parse(text):
    _, head, body = text.split('---', 2)
    meta = {}
    for line in head.strip().split('\n'):
        k, _, v = line.partition(': ')
        try:
            meta[k] = json.loads(v)
        except ValueError:
            meta[k] = v
    return meta, body.strip()


def keynum(key):
    return tuple(map(int, re.findall(r'\d+', key)))


def numbers():
    """key -> issue number, from commit OLD (knows removed tickets), then the current files."""
    out = {}
    for c in (OLD, None):
        for f in tree(c):
            m = parse(read(c, f))[0]
            if m.get('issue'):
                out[m['key']] = m['issue']['number']
    return out


def title_of(meta):
    k = meta['key']
    if '-T' not in k:
        return f"[{k}] {meta['title']}"
    e, t = keynum(k)
    return f"[Fin-E{e}T{t:02d}] {meta['title']}"


def render(path, commit, nums, order=None, keep_replan=False):
    order = order or ('file' if commit else 'num')  # live text was published in file-name order
    meta, body = parse(read(commit, path))
    ref = lambda k: f"#{nums[k]}" if k in nums else f'#NEW-{k}'
    epic = path.endswith('/epic.md')
    if epic and not keep_replan:
        body = re.sub(r'(?ms)^## Re-plan .*?(?=^## |\Z)', '', body).strip()
    out = body + '\n\n## Architecture\n' + '\n'.join(
        f"- [{r}]({SAGE}context/finadvisor/arch/{r})" for r in meta.get('arch_refs') or [])
    if epic:
        folder = os.path.dirname(path) + '/tickets/'
        files = sorted(f for f in tree(commit) if f.startswith(folder))
        kids = [parse(read(commit, f))[0] for f in files]
        if order == 'num':
            kids.sort(key=lambda m: keynum(m['key']))
        out += '\n\n## Tickets\n' + '\n'.join(f"- [ ] {ref(m['key'])} [{m['key']}] {m['title']}" for m in kids)
    else:
        deps = meta.get('depends_on') or []
        out += '\n\n## Depends on\n' + ('\n'.join(f'- {ref(d)} [{d}]' for d in deps) if deps else '- None')
    return out + f'\n\n---\nPlan file: [{path}]({SAGE}{path})\n'


def norm(s):
    return '\n'.join(l.rstrip() for l in s.replace('\r\n', '\n').split('\n')).strip()


def diff(a, b):
    return [l for l in difflib.unified_diff(norm(a).split('\n'), norm(b).split('\n'), 'rendered-old', 'live',
                                            lineterm='', n=0)][2:]


def anchor(line):
    return re.sub('-{2,}', '-', line.rstrip())


@functools.lru_cache(None)
def history():
    """Every line any epic/ticket file ever had in git."""
    text = run('git', 'log', '--all', '-p', '--format=', '--', EPICDIR)
    return frozenset(anchor(l[1:]) for l in text.split('\n') if l.startswith('+'))


def carried_keys(line):
    """0dc141f re-keyed three carried tickets; GitHub text published before it kept the old keys."""
    for new, old in (('E7-T15', 'E2-T5'), ('E3-T6', 'E8-T1'), ('E8-T8', 'E9-T1')):
        line = re.sub(rf'\b{new}\b', old, line)
    return line


def older_lines_only(rendered, live):
    ref = r'- (\[ \] )?#(\d+) \['  # generated list lines: unticked box or dependency
    have = {anchor(l) for l in norm(rendered).split('\n')}
    lines = [anchor(l) for l in norm(live).split('\n')]
    nums = lambda ls: sorted(m[2] for l in ls if (m := re.match(ref, l)))
    if nums(lines) != nums(have):
        return False
    for l in lines:
        if l in have or l in history() or l in {anchor(carried_keys(h)) for h in have}:
            continue
        m = re.match(ref + r'E\d+-T\d+\](?: (.*))?$', l)
        if not m or (m[3] and f'title: "{m[3]}"' not in history()):
            return False
    return True


def classify(path, live, nums):
    """Is live (title, body) explained by render(old)? -> (verdict, detail). verdict: same|renderer|git|person."""
    meta = parse(read(OLD, path))[0]
    body_ok = norm(render(path, OLD, nums)) == norm(live['body'])
    if body_ok and live['title'] == title_of(meta):
        return 'same', ''
    commits = [OLD] + run('git', 'log', '--format=%h', OLD, '--', os.path.dirname(path).replace('/tickets', '')).split()
    bodies, titles = {}, {}
    for c in commits:
        if path not in tree(c):
            continue
        try:
            titles.setdefault(norm(title_of(parse(read(c, path))[0])), c)
            for order in ('file', 'num'):
                for keep in (False, True):
                    bodies.setdefault(norm(render(path, c, nums, order, keep)), (c, order, keep))
        except (KeyError, ValueError, RuntimeError):
            continue
    detail = []
    if live['title'] != title_of(meta):
        detail.append(f"title: live `{live['title']}` vs rendered `{title_of(meta)}`"
                      + (f" (git {titles[live['title']]})" if live['title'] in titles else ''))
    if not body_ok:
        detail += diff(render(path, OLD, nums), live['body'])
    hit = bodies.get(norm(live['body']))
    if (body_ok or hit) and (live['title'] == title_of(meta) or live['title'] in titles):
        c, order, keep = hit or (OLD, 'file', False)
        kind = 'git' if c != OLD else 'renderer'
        return kind, f'matches commit {c}, ticket order {order}, re-plan section {"kept" if keep else "dropped"}\n' + '\n'.join(detail)
    # an epic list differing only in order or in retitled/renamed lines of existing issues is renderer/history
    if path.endswith('/epic.md') and live['title'] == title_of(meta):
        def split(s):
            lines = norm(s).split('\n')
            return ([l for l in lines if not l.startswith('- [ ] #')],
                    sorted(re.match(r'- \[ \] #(\d+)', l)[1] for l in lines if l.startswith('- [ ] #')))
        for c in commits:
            if path in tree(c):
                for keep in (False, True):
                    if split(render(path, c, nums, 'file', keep)) == split(live['body']):
                        return 'renderer', (f'matches commit {c} except ticket-list order/titles (same issue numbers, '
                                            'no ticked box)\n' + '\n'.join(detail))
    if live['title'] == title_of(meta) and older_lines_only(render(path, OLD, nums), live['body']):
        return 'git', ('every live-only line is text of an older git version of the files (pre-renumber keys, old '
                       'list title) or the old `--` anchor form; same issue numbers, no ticked box\n' + '\n'.join(detail))
    return 'person', '\n'.join(detail)


def scan(*texts):
    return [f'{n}: {m.group(0)[:60]}' for n, rx in SENSITIVE.items() for t in texts for m in re.finditer(rx, t)]


def rows():
    if not os.path.exists(INPUT):
        with open(INPUT, 'w') as h:
            h.write(read(None, os.path.relpath(W + '/publish-diff.md', ROOT)))
    have, new = [], []
    for line in open(INPUT):
        m = re.match(r'\| (E[\w-]+) \| (\d+|-) \|.*\| (context/\S+) \|$', line.strip())
        if m:
            (new if m[2] == '-' else have).append((m[1], None if m[2] == '-' else int(m[2]), m[3]))
    have = [r for r in have if r[1] != DROPPED]
    assert len(have) == 12 and {n for _, n, _ in have} == UPDATES and not new, (have, new)
    return have


FIELDS = 'number,title,body,state,stateReason,labels,milestone,assignees,updatedAt,comments'


def live(numbers_):
    return {n: json.loads(gh('issue', 'view', str(n), '-R', REPO, '--json', FIELDS)) for n in numbers_}


def snapshot(have):
    if not os.path.exists(BEFORE):
        got = live([n for _, n, _ in have] + [DROPPED])
        with open(BEFORE, 'x') as h:
            json.dump(list(got.values()), h, indent=1)
    return {i['number']: i for i in json.load(open(BEFORE))}


def board_items():
    return {i['content'].get('number'): i for i in json.loads(gh(
        'project', 'item-list', BOARD, '--owner', OWNER, '--limit', '500', '--format', 'json'))['items']
        if i['content'].get('repository', REPO) == REPO}


def size_changes(have):
    out = []
    for key, n, path in have:
        if '/tickets/' not in path:
            continue
        a, b = parse(read(OLD, path))[0].get('size'), parse(read(None, path))[0].get('size')
        if a != b:
            out.append((key, n, a, b))
    return out


def plan(have, before):
    nums = numbers()
    out = []
    for key, n, path in have:
        live = before[n]
        verdict, detail = classify(path, live, nums)
        title, body = title_of(parse(read(None, path))[0]), render(path, None, nums)
        hits = scan(title, body)
        if hits:
            action, why = 'skip', 'sensitive text: ' + '; '.join(hits)
        elif title == live['title'] and norm(body) == norm(live['body']):
            action, why = 'skip', 'already equal to the file'
        elif verdict == 'person':
            action, why = 'skip', 'person-added or unexplained text'
        else:
            action, why = 'overwrite', ''
        out.append(dict(key=key, number=n, path=path, action=action, why=why, verdict=verdict, detail=detail,
                        title=title, body=body, state=live['state']))
    return out


def dry(have, before):
    p = plan(have, before)
    nums = numbers()
    board = board_items()
    bodies_dir = tempfile.mkdtemp(prefix='publish-v31-')
    for k, body in [(r['key'], r['body']) for r in p]:
        with open(f'{bodies_dir}/{k}.md', 'w') as h:
            h.write(body)
    L = ['# Publish dry run (no GitHub write)', '', f'Rendered bodies: {bodies_dir}', '', '## Render rule',
         'Title: ticket `[Fin-E{n}T{XX}] <title>`, epic `[E{n}] <title>`.',
         'Body: file body after the frontmatter, stripped (epics: `## Re-plan ...` sections dropped); `## Architecture` '
         f'list `- [ref]({SAGE}context/finadvisor/arch/ref)`; tickets `## Depends on` `- #N [KEY]` or `- None`; epics '
         '`## Tickets` `- [ ] #N [KEY] title` in file-name order; then `---` and `Plan file: [path](url)`.',
         'Compared after line-ending and trailing-space normalization.', '', '## Counts']
    count = {}
    for r in p:
        c = r['action'] + (': ' + r['why'].split(':')[0] if r['why'] else '')
        count[c] = count.get(c, 0) + 1
    L += [f'- {c}: {n}' for c, n in sorted(count.items())] + [f'- total rows: {len(p)}', '- render(old) verdicts: ' + ', '.join(
              f"{v} {sum(r['verdict'] == v for r in p)}" for v in ('same', 'renderer', 'git', 'person'))]
    L += ['', '## Live title or body differs from render(old file)']
    for r in p:
        if r['verdict'] != 'same':
            L += [f"### {r['key']} #{r['number']}: {r['verdict']} -> {r['action']}", '```diff', r['detail'], '```']
    if all(r['verdict'] == 'same' for r in p):
        L.append('None.')
    L += ['', '## Size/Estimate changes (file size c9e7d7c -> now; Status never sent)']
    ch = size_changes(have)
    L += [f"- {k} #{n}: {a} -> {b}, Estimate {EST[a]} -> {EST[b]}; board now size={board[n].get('size')} "
          f"estimate={board[n].get('estimate')}" for k, n, a, b in ch] or ['None.']
    missing = [n for _, n, _ in have if n not in board]
    L += ['', f'Existing issues not on the board: {missing or "none"}']
    hits = [(r['key'], scan(r['title'], r['body'])) for r in p]
    L += ['', '## Sensitive-text scan (ruling 9)'] + ([f'- {k}: {h}' for k, h in hits if h] or [f'No hit in {len(p)} titles and bodies.'])
    L += ['', '## All rows', '| Key | Issue | State | Verdict | Action | New title |', '|---|---|---|---|---|---|']
    L += [f"| {r['key']} | {r['number']} | {r['state']} | {r['verdict']} | {r['action']} {r['why']} | {r['title']} |" for r in p]
    with open(REPORT, 'w') as h:
        h.write('\n'.join(L) + '\n')
    print('\n'.join(L[L.index('## Counts'):L.index('## Live title or body differs from render(old file)')]))
    print('differs:', [(r['key'], r['verdict']) for r in p if r['verdict'] != 'same'])
    print('size changes:', ch, 'missing from board:', missing, 'scan hits:', [h for h in hits if h[1]])


# ---- write mode (phase B) ----
def body_file(body):
    fd, name = tempfile.mkstemp(suffix='.md')
    with os.fdopen(fd, 'w') as h:
        h.write(body)
    return name


def set_fields(item, values):
    project = json.loads(gh('project', 'view', BOARD, '--owner', OWNER, '--format', 'json'))['id']
    fields = {f['name']: f for f in json.loads(gh(
        'project', 'field-list', BOARD, '--owner', OWNER, '--format', 'json'))['fields']}
    for name, v in values.items():
        f = fields[name]
        if 'options' in f:
            flag, val = '--single-select-option-id', next(o['id'] for o in f['options'] if o['name'] == v)
        else:
            flag, val = ('--number' if name == 'Estimate' else '--text'), str(v)
        gh_write('project', 'item-edit', '--id', item, '--project-id', project, '--field-id', f['id'], flag, val)


def write(have, before, limit):
    global writes
    writes = True
    done, used = logged(), 0
    p = plan(have, before)
    for r in p:
        if (r['key'], 'update') in done:
            continue
        if r['action'] == 'skip':
            log(key=r['key'], action='update', number=r['number'], skipped=r['why'], ok=True)
            continue
        if used >= limit:
            return print(f'limit reached after {used} issue writes; rerun to continue')
        assert '#NEW-' not in r['body'], r['key']
        now = json.loads(gh('issue', 'view', str(r['number']), '-R', REPO, '--json', 'title,body'))
        old = before[r['number']]
        if now['title'] == r['title'] and norm(now['body']) == norm(r['body']):
            log(key=r['key'], action='update', number=r['number'], skipped='already equal', ok=True)
        elif now['title'] != old['title'] or norm(now['body']) != norm(old['body']):
            log(key=r['key'], action='update', number=r['number'], skipped='changed since snapshot', ok=False)
            print('SKIP changed since snapshot', r['key'], flush=True)
        else:
            gh_write('issue', 'edit', str(r['number']), '-R', REPO, '--title', r['title'],
                     '--body-file', body_file(r['body']))
            log(key=r['key'], action='update', number=r['number'], ok=True)
            used += 1
            print('updated', r['key'], r['number'], flush=True)
    board = board_items()
    for key, n, _, size in size_changes(have):
        if (key, 'size') not in done:
            set_fields(board[n]['id'], {'Size': size, 'Estimate': EST[size]})
            log(key=key, action='size', number=n, size=size, ok=True)
    was = {i['content'].get('number'): i.get('status') for i in json.load(open(W + '/board-before.json'))['items']}
    now = board_items()
    moved = [(n, s, now.get(n, {}).get('status')) for n, s in was.items() if now.get(n, {}).get('status') != s]
    print('existing items whose Status differs from board-before.json:', moved or 'none')


def selftest():
    assert title_of({'key': 'E2-T9', 'title': 'x'}) == '[Fin-E2T09] x' and title_of({'key': 'E2', 'title': 'y'}) == '[E2] y'
    assert norm('a \r\nb\n\n') == 'a\nb'
    assert scan('demo-openai-api-key task-definition-rollback') == []
    old = 'a\n- #5 [E3-T6]'
    assert older_lines_only(old, 'a\n- #5 [E8-T1]') and not older_lines_only(old, 'a\nmy zzqx note 7731\n- #5 [E3-T6]')
    assert not older_lines_only('- [ ] #5 [E3-T6] t', '- [x] #5 [E3-T6] t')
    assert scan('a@b.io') and scan('sk-' + 'a' * 20) and scan('Co-Authored-By: x')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--limit', type=int, default=1000)
    args = ap.parse_args()
    selftest()
    have = rows()
    before = snapshot(have)
    if args.write:
        write(have, before, args.limit)
    else:
        dry(have, live([n for _, n, _ in have]))  # dry run compares with fresh live data
