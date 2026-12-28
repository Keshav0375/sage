#!/usr/bin/env python3
"""v3.4 second pass: three splits, 147 -> 150 tickets. Keys change once, never in a chain. --root <finadvisor copy>: dry run."""
import glob, json, os, re, sys
N = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(N + '/../../..')
C = (os.path.abspath(sys.argv[sys.argv.index('--root') + 1]) if '--root' in sys.argv else REPO + '/context/finadvisor') + '/'
SPLIT = {'E2-T2b': 'E2-T3', 'E7-T13b': 'E7-T14', 'E7-T20b': 'E7-T22'}
KEYS = {f'E2-T{n}': f'E2-T{n+1}' for n in range(3, 17)}
KEYS |= {f'E7-T{n}': f'E7-T{n+1}' for n in range(14, 21)} | {f'E7-T{n}': f'E7-T{n+2}' for n in range(21, 24)}
src = open(N + '/apply_v34.py').read()
num = lambda k: tuple(map(int, re.findall(r'\d+', k)))
exec(src[src.index('TOK = re.compile'):src.index('def selfcheck()')].replace('[2378]', '[27]'))
B = re.compile(r'(?<![A-Za-z0-9_])(E[27]-)?T(2|13|20)b(?![A-Za-z0-9])')


def line_(l, folder, where):
    if re.match(r'(branch|pr|issue):', l):
        return l
    keep = []

    def hold(m):
        ep = m[1] or f'E{folder}-'
        keep.append((SPLIT[f'{ep}T{m[2]}b'], bool(m[1])))
        return f'\x00{len(keep) - 1}\x00'

    l = map_line(B.sub(hold, l), folder, where)
    return re.sub(r'\x00(\d+)\x00', lambda m: keep[int(m[1])][0] if keep[int(m[1])][1] else 'T' + keep[int(m[1])][0].split('-T')[1], l)


for f, a, b in [(2, 'see T2, T2b and T3', 'see T2, T3 and T4'), (7, 'T13..T16', 'T13, E7-T15..T17'), (None, 'E7-T20b, E7-T21', 'E7-T22, E7-T23'),
                (None, 'E2-T1 E2-T16', 'E2-T1 E2-T17'), (None, 'Fin-E7T21', 'Fin-E7T23'), (None, 'key: "E2-T2b"', 'key: "E2-T3"')]:
    assert line_(a, f, 'self') == b, (a, line_(a, f, 'self'), b)
SHORT.clear()
E = C + 'epic/'
if len(glob.glob(E + 'E[0-9]-*/tickets/*.md')) != 147:
    sys.exit('not 147 tickets: already applied?')
fold = lambda f: int(m[1]) if (m := re.search(r'/epic/E(\d)-', f)) else None
paths = [f for f in glob.glob(E + '**/*.md', recursive=True) if '/_v2/' not in f
         and not f.endswith(('ticket-renumber.md', 'v2-ticket-map.md')) and not re.search(r'/epic/E[01]-', f)]
paths += [f for x in ('md', 'mmd', 'py', 'svg') for f in glob.glob(C + 'arch/**/*.' + x, recursive=True) if '/history/' not in f]


def conv(f, folder):
    s = open(f, encoding='utf-8').read().split('\n')
    return '\n'.join(line_(l, folder, f'{os.path.relpath(f, C)}:{i}') for i, l in enumerate(s, 1))


out, gone = {}, []
for f in paths:
    t = f
    if '/tickets/' in f:
        k = re.match(r'(E\d-T\d+)-', os.path.basename(f))[1]
        t = f.replace(k + '-', KEYS.get(k, k) + '-')
        if t != f:
            gone.append(f)
    assert t not in out
    out[t] = conv(f, fold(f))
D = {'E2': 'E2-llm-gateway', 'E7': 'E7-infra-and-delivery'}
for k, new in SPLIT.items():
    f, = glob.glob(N + f'/split/{k}-*.md')
    out[f'{E}{D[k[:2]]}/tickets/{new}-{os.path.basename(f)[len(k) + 1:]}'] = conv(f, int(k[1]))
T = {}
for f, s in out.items():
    if '/tickets/' in f:
        fm = dict(l.split(': ', 1) for l in s.split('\n---\n')[0].split('\n')[1:])
        k = json.loads(fm['key'])
        assert k not in T and os.path.basename(f).startswith(k + '-'), f
        T[k] = json.loads(fm['depends_on'])
bad = [(k, d) for k, v in T.items() for d in v if num(d) >= num(k)]
assert not bad, bad
assert len(T) == 150 - 28, len(T)
for f in gone:
    os.remove(f)
for f, s in out.items():
    open(f, 'w', encoding='utf-8').write(s)
# ticket-renumber.md: the "After" column gets the final key
rn = E + 'ticket-renumber.md'
head, v = open(rn).read().split('## 2026-12-27 v3.4')
rows = []
for l in v.split('\n'):
    c = l.split(' | ')
    rows.append(' | '.join([c[0], KEYS.get(c[1], c[1])] + c[2:]) if l.startswith('| ') and len(c) > 3 else l)
v = '\n'.join(rows)
afters = {r.split(' | ')[1] for r in rows if r.startswith('| ') and ' | ' in r}
v = v.rstrip('\n') + '\n' + ''.join(f'| {a} | {b} | see ticket | second pass |\n' for a, b in KEYS.items() if b not in afters)
v += ''.join(f'| new | {b} | none yet | split from {a[:-1]} |\n' for a, b in SPLIT.items())
open(rn, 'w').write(head + '## 2026-12-27 v3.4' + v)
print('tickets', len(glob.glob(E + 'E[0-9]-*/tickets/*.md')), 'short forms', len(SHORT))
for w, a, b in SHORT:
    p = next((j for j, (x, y) in enumerate(zip(a, b)) if x != y), 0)
    print(f'{w}\n  - {a[max(0, p - 60):p + 60]}\n  + {b[max(0, p - 60):p + 80]}')
