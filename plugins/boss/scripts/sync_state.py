"""Publish the state files of sage (context/, memory/, .epic/): commit, push, PR, merge, move local main.
No LLM. The boss mod starts it on a clock. The working files are never changed or stashed, so it is
safe while agents write: the commit is built in a separate index.

  python3 -I sync_state.py --root <sage> [--every-min 15] [--skip <path or folder> ...]

Prints one line: `sync: <result>`. Exit 1 only when a person must look (the reason is in the line).
Not published: plugins/, context/policy.json and other code (they need a reviewed PR), git-ignored files,
files where gitleaks finds a secret, files with personal data, and files that are not text.
"""
import argparse, fcntl, json, os, re, subprocess, sys, tempfile, time, tomllib

POLICY = 'context/policy.json'  # code: it goes to main only through a reviewed PR
DIAGRAM = re.compile(r'context/[^/]+/arch/diagrams/[^/]+\.(png|svg)$')  # the only files that are not text and may go out
# a North American phone number, a private mailbox; 555 numbers are examples
PERSONAL = re.compile(
    r'(?<![\w.\-/])(?:\+?1[\s.-]?)?(?:\((?!555)\d{3}\)\s?|(?!555)\d{3}[\s.-])(?!555)\d{3}[\s.-]\d{4}(?![\w\-])'
    r'|\b[\w.+-]+@(?:gmail|outlook|hotmail|yahoo|icloud|proton(?:mail)?|live)\.\w+')
STATE = ('context', 'memory', '.epic')


class Stop(Exception):
    pass


def sh(root, *args, env=None, ok=(0,)):
    r = subprocess.run(list(args), cwd=root, capture_output=True, text=True, env={**os.environ, **(env or {})})
    if r.returncode not in ok:
        raise Stop(f'{" ".join(args[:3])}: {(r.stderr or r.stdout).strip()[:300]}')
    return r.stdout.strip()


def is_ancestor(root, a, b):
    return subprocess.run(['git', 'merge-base', '--is-ancestor', a, b], cwd=root).returncode == 0


def own_values(root):
    """Patterns of the owner's email, phone, street and postal code. They stay in memory: never print one."""
    out = [subprocess.run(['git', 'config', 'user.email'], cwd=root, capture_output=True, text=True).stdout]
    try:
        with open(os.path.expanduser('~/AutoApply/profile.toml'), 'rb') as f:
            person = tomllib.load(f).get('person', {})
        out += [str(person.get(k) or '') for k in ('email', 'phone', 'street', 'postal_code')]
    except FileNotFoundError:
        pass
    # the same value with other separators, or none, is the same value
    parts = [re.findall(r'\d' if re.fullmatch(r'[\d\s().+-]+', v) else r'[^\W_]', v) for v in out]
    return [re.compile((r'(?<!\d)(?:1\W{0,3})?' if p[0].isdigit() else '') + r'[\W_]{0,3}'.join(p) + (r'(?!\d)' if p[-1].isdigit() else ''), re.I) for p in
            (p[1:] if len(p) == 11 and p[0] == '1' else p for p in parts) if len(p) > 5]


def personal(data, own=()):
    """True when the bytes of a file hold personal data."""
    # JSON writes a line end as a backslash and a letter; that letter is not part of a value
    text = re.sub(r'\\[nrt]', ' ', data.decode('utf-8', 'replace'))
    return bool(PERSONAL.search(text)) or any(v.search(text) for v in own)


def is_text(data):
    if data.lstrip()[:5] == b'%PDF-':
        return False  # a PDF can hold only ASCII
    try:
        return '\0' not in data.decode('utf-8')
    except UnicodeDecodeError:
        return False


def unsafe(root, files, env):
    """The staged files that must not go to the public repo."""
    bad = set()
    own = own_values(root)
    with tempfile.TemporaryDirectory() as d:
        copy = os.path.realpath(os.path.join(d, 'files'))
        os.makedirs(copy)
        # what the commit will hold: an agent can write the working file again at any moment
        subprocess.run(['git', 'checkout-index', '-z', '--stdin', f'--prefix={copy}/'], cwd=root, input='\0'.join(files).encode(),
                       env={**os.environ, **env}, check=True, capture_output=True)
        for f in files:
            if os.path.islink(os.path.join(copy, f)):
                bad.add(f)
                continue
            with open(os.path.join(copy, f), 'rb') as src:
                data = src.read()
            if personal(data, own) or not (is_text(data) or DIAGRAM.match(f)):
                bad.add(f)
        report = os.path.join(d, 'leaks.json')
        sh(root, 'gitleaks', 'dir', copy, '--no-banner', '--redact', '--ignore-gitleaks-allow', '--report-format', 'json', '--report-path', report, ok=(0, 1))
        with open(report) as r:
            bad |= {os.path.relpath(os.path.realpath(x['File']), copy) for x in json.load(r) or []}
    return bad


def build_commit(root, skip):
    """A commit of the state files on top of HEAD (or None), the file count, and the files kept back."""
    with tempfile.TemporaryDirectory() as d:
        env = {'GIT_INDEX_FILE': os.path.join(d, 'index')}

        def diff(*a):
            return [f for f in sh(root, 'git', 'diff', '--cached', '--name-only', '--no-renames', '-z', *a, 'HEAD', env=env).split('\0') if f]

        sh(root, 'git', 'read-tree', 'HEAD', env=env)
        # git refuses a path it does not know: a repo may have no .epic/ yet
        there = [s for s in STATE if os.path.exists(os.path.join(root, s)) or sh(root, 'git', 'ls-files', '--', s, env=env)]
        sh(root, 'git', 'add', '-A', '--', *there, *[f':(exclude){s}' for s in [POLICY, *skip]], env=env)
        bad = unsafe(root, diff('--diff-filter=d'), env)
        for f in bad:
            sh(root, 'git', 'reset', '-q', 'HEAD', '--', f, env=env)
        files = diff()
        if not files:
            return None, 0, bad
        tree = sh(root, 'git', 'write-tree', env=env)
        areas = sorted({'/'.join(f.split('/')[:2]) for f in files})
        return sh(root, 'git', 'commit-tree', tree, '-p', 'HEAD', '-m', f'state: {len(files)} files ({", ".join(areas)})'), len(files), bad


def finish(root, pending):
    """Merge the PR of a pushed state commit, then move local main onto it. Safe to run again."""
    with open(pending) as f:
        p = json.load(f)
    if not p.get('pr'):
        p['pr'] = sh(root, 'gh', 'pr', 'create', '--base', 'main', '--head', p['branch'], '--title', p['title'],
                     '--body', 'State files that sage agents wrote. Made by `plugins/boss/scripts/sync_state.py`.').splitlines()[-1]
        with open(pending, 'w') as f:
            json.dump(p, f)
    for left in (4, 3, 2, 1, 0):
        state = sh(root, 'gh', 'pr', 'view', p['pr'], '--json', 'state', '--jq', '.state')
        if state == 'MERGED':
            break
        if state == 'CLOSED':
            raise Stop(f'{p["pr"]} was closed by a person. Nothing is published until you reopen it or move {pending} to the Trash')
        r = subprocess.run(['gh', 'pr', 'merge', p['pr'], '--merge'], cwd=root, capture_output=True, text=True)
        if r.returncode and not left:
            raise Stop(f'{p["pr"]} does not merge: {r.stderr.strip()[:200]}')
        if r.returncode:
            time.sleep(3)  # GitHub needs a moment to compute mergeability
    subprocess.run(['git', 'push', '-q', 'origin', '--delete', p['branch']], cwd=root, capture_output=True)
    # another session can switch the branch while the PR merges: move main only
    if sh(root, 'git', 'rev-parse', '--abbrev-ref', 'HEAD') == 'main' and sh(root, 'git', 'rev-parse', 'HEAD') == p['base']:
        sh(root, 'git', 'reset', '-q', p['sha'])  # mixed: moves main and the index, keeps every file as it is
    os.remove(pending)
    return p['pr']


def sync(root, skip, run):
    pending = os.path.join(run, 'sync-pending.json')
    if sh(root, 'git', 'rev-parse', '--abbrev-ref', 'HEAD') != 'main':
        return 'skipped, the checkout is not on main'
    if sh(root, 'git', 'diff', '--cached', '--name-only'):
        return 'skipped, there are staged changes'
    if os.path.exists(pending):
        finish(root, pending)
    sh(root, 'git', 'fetch', '-q', 'origin', 'main')
    # an update that touches a file with local edits is refused here and tried again next time
    subprocess.run(['git', 'merge', '-q', '--ff-only', 'origin/main'], cwd=root, capture_output=True)
    if not is_ancestor(root, 'HEAD', 'origin/main'):
        raise Stop('local main has commits that origin/main does not have')
    sha, n, bad = build_commit(root, skip)
    note = f'; kept back: {", ".join(sorted(bad))}' if bad else ''
    if not sha:
        return 'nothing to publish' + note
    branch = f'auto/state-{sha[:10]}'
    sh(root, 'git', 'push', '-q', 'origin', f'{sha}:refs/heads/{branch}')
    with open(pending, 'w') as f:
        json.dump({'sha': sha, 'base': sh(root, 'git', 'rev-parse', 'HEAD'), 'branch': branch, 'title': sh(root, 'git', 'log', '-1', '--format=%s', sha)}, f)
    pr = finish(root, pending)
    sh(root, 'git', 'fetch', '-q', 'origin', 'main')
    subprocess.run(['git', 'merge', '-q', '--ff-only', 'origin/main'], cwd=root, capture_output=True)
    return f'merged {n} files in {pr}{note}'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', required=True)
    ap.add_argument('--every-min', type=float, default=0)
    ap.add_argument('--skip', nargs='*', default=[])
    a = ap.parse_args()
    root = os.path.abspath(a.root)
    run = os.path.join(root, 'context', '.runtime')
    os.makedirs(run, exist_ok=True)
    stamp = os.path.join(run, 'sync-last')
    with open(os.path.join(run, 'sync.lock'), 'w') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            print('sync: another session runs it')
            return 0
        if os.path.exists(stamp) and time.time() - os.path.getmtime(stamp) < a.every_min * 60:
            print('sync: not due')
            return 0
        open(stamp, 'w').close()
        try:
            print('sync:', sync(root, a.skip, run))
            return 0
        except (Stop, OSError, ValueError, subprocess.SubprocessError) as e:
            print('sync: FAILED', e)
            return 1


if __name__ == '__main__':
    sys.exit(main())
