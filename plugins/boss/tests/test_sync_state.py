"""Self-check of sync_state.py on a throwaway repo with a fake gh. Run: python3 -I plugins/boss/tests/test_sync_state.py"""
import os, subprocess, sys, tempfile

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts', 'sync_state.py')
GH = r'''#!/bin/sh
# create: remember the branch; view: the state; merge: merge the branch on the bare origin
case "$2" in
  create) while [ "$1" != "--head" ]; do shift; done; echo "$2" > "$GH_DIR/branch"; echo OPEN > "$GH_DIR/state"; echo https://x/pull/1;;
  view) cat "$GH_DIR/state";;
  merge) [ -e "$GH_DIR/broken" ] && { echo conflict >&2; exit 1; }
    W=$(mktemp -d "$GH_DIR/w.XXXX"); git clone -q "$GH_DIR/origin.git" "$W" && cd "$W" &&
    git -c user.name=t -c user.email=t@t merge -q --no-ff -m merge "origin/$(cat "$GH_DIR/branch")" && git push -q origin main && echo MERGED > "$GH_DIR/state";;
esac
'''


def main():
    with tempfile.TemporaryDirectory() as d:
        root, bin_ = os.path.join(d, 'sage'), os.path.join(d, 'bin')
        os.makedirs(bin_)
        with open(os.path.join(bin_, 'gh'), 'w') as f:
            f.write(GH)
        os.chmod(os.path.join(bin_, 'gh'), 0o755)
        env = {**os.environ, 'GH_DIR': d, 'HOME': d, 'PATH': bin_ + os.pathsep + os.environ['PATH']}

        def git(*a):
            return subprocess.run(['git', *a], cwd=root, check=True, capture_output=True, text=True).stdout.rstrip()

        def run(*a):
            return subprocess.run([sys.executable, '-I', SCRIPT, '--root', root, *a], env=env, capture_output=True, text=True).stdout.strip()

        def write(path, text):
            os.makedirs(os.path.dirname(os.path.join(root, path)), exist_ok=True)
            with open(os.path.join(root, path), 'w') as f:
                f.write(text)

        subprocess.run(['git', 'init', '-q', '--bare', '-b', 'main', os.path.join(d, 'origin.git')], check=True)
        subprocess.run(['git', 'clone', '-q', os.path.join(d, 'origin.git'), root], check=True, capture_output=True)
        git('checkout', '-q', '-B', 'main')
        git('config', 'user.name', 't')
        git('config', 'user.email', 'owner@example.com')
        for path, text in {'.gitignore': 'context/.runtime/\n', 'context/a.md': 'one\n', 'memory/old.md': 'x\n', 'plugins/p.py': 'x\n'}.items():
            write(path, text)
        git('add', '-A')
        git('commit', '-qm', 'init')
        git('push', '-q', 'origin', 'main')

        assert run() == 'sync: nothing to publish'  # no .epic/ yet

        # an edit, a new file and a delete are merged; code, a secret and the owner's email stay local
        write('context/a.md', 'two\n')
        write('memory/new file.md', 'n\n')
        os.remove(os.path.join(root, 'memory/old.md'))
        write('plugins/p.py', 'edited\n')
        write('.epic/finadvisor/state.md', 'e\n')
        write('memory/me.md', 'owner@example.com\n')
        write('memory/key.txt', 'aws_key = "AKIA' + 'Z7QX4MNB2VRTLK5W"\n')
        # personal data, a file that is not text and the policy stay local too; an example number goes out
        os.makedirs(os.path.join(d, 'AutoApply'))
        with open(os.path.join(d, 'AutoApply', 'profile.toml'), 'w') as f:
            f.write('[person]\nstreet = "12 Sample Street"\nphone = "+1 (416) ' + '867-5309"\npostal_code = "K1A' + ' 0B1"\n')
        write('memory/phone.md', 'call (416) ' + '867-5309\n')
        write('memory/street.md', 'at 12 sample street\n')
        write('memory/postal.md', 'k1a' + '0b1\n')
        write('memory/json.jsonl', '{"t": "a\\n12 sample street"}\n')
        write('memory/json2.jsonl', '{"t": "a\\n212-' + '867-5309"}\n')
        write('memory/glued.md', 'tel416' + '8675309 and 12 Sample Streets\n')
        write('memory/digits.md', 'x=416' + '8675309\n')
        write('memory/plus.md', '+1416' + '8675309\n')
        write('memory/set.md', 'phone=212-' + '867-5309\n')
        write('memory/ascii.txt', '%PDF-1.4 abc\n')
        write('context/p/arch/diagrams/cv.pdf', '%PDF \0')
        write('memory/mail.md', 'someone@' + 'gmail.com\n')
        write('memory/cv.pdf', '%PDF \0')
        write('context/policy.json', '{}')
        write('memory/new file.md', 'call (416) 555-0100, id 1234168675309, M5V 2T6\n')
        out = run()
        kept = ['context/p/arch/diagrams/cv.pdf', 'memory/ascii.txt', 'memory/cv.pdf', 'memory/digits.md', 'memory/glued.md', 'memory/json.jsonl', 'memory/json2.jsonl', 'memory/key.txt', 'memory/mail.md', 'memory/me.md', 'memory/phone.md', 'memory/plus.md', 'memory/postal.md', 'memory/set.md', 'memory/street.md']
        assert out.endswith('kept back: ' + ', '.join(kept)), out
        assert 'merged 4 files' in out and 'memory/me.md' in out and 'memory/key.txt' in out, out
        tree = git('ls-tree', '-r', '--name-only', 'origin/main').splitlines()
        assert '.epic/finadvisor/state.md' in tree and 'memory/new file.md' in tree and 'memory/old.md' not in tree and 'memory/key.txt' not in tree, tree
        assert git('show', 'origin/main:plugins/p.py') == 'x'
        assert git('rev-parse', 'HEAD') == git('rev-parse', 'origin/main')
        left = git('status', '--short', '-uall').splitlines()
        assert sorted(x.split()[-1] for x in left) == sorted([*kept, 'context/policy.json', 'plugins/p.py']), left
        assert 'nothing to publish' in run()
        assert 'not due' in run('--every-min', '15')

        # a merge that fails changes nothing local; the next run finishes the same PR, then takes newer edits
        write('context/a.md', 'three\n')
        broken = os.path.join(d, 'broken')
        open(broken, 'w').close()
        head = git('rev-parse', 'HEAD')
        assert 'FAILED' in run() and git('rev-parse', 'HEAD') == head
        write('context/a.md', 'four\n')
        os.remove(broken)
        out = run()
        assert 'merged 1 files' in out, out
        assert git('show', 'origin/main:context/a.md') == 'four'

        # a PR that a person closed is not replaced by a new one
        write('context/a.md', 'five\n')
        open(broken, 'w').close()
        assert 'FAILED' in run()
        os.remove(broken)
        with open(os.path.join(d, 'state'), 'w') as f:
            f.write('CLOSED')
        assert 'closed by a person' in run() and git('show', 'origin/main:context/a.md') == 'four'
    print('ok')


main()
