"""Check every relative link and #anchor in arch/, and arch_refs of open tickets."""
import glob, json, os, re, sys
A = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + '/../../../context/finadvisor') + '/'
def slugs(f):
    out, seen, code = set(), {}, False
    for l in open(f, encoding='utf-8'):
        if l.startswith('```'): code = not code
        out.update(re.findall(r'<a (?:id|name)="([^"]+)"', l))
        m = re.match(r'#{1,6} (.*)', l)
        if m and not code:
            t = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', m[1].strip()).lower()
            s = re.sub(r'[^\w\- ]', '', t).replace(' ', '-')
            n = seen.get(s, 0); seen[s] = n + 1; out.add(f'{s}-{n}' if n else s)
    return out
C, bad = {}, []
def check(src, base, link):
    p, _, a = link.partition('#'); f = os.path.normpath(os.path.join(base, p)) if p else src
    if not os.path.exists(f): return bad.append(f'{src}: no file {link}')
    if a and f.endswith('.md') and a not in C.setdefault(f, slugs(f)): bad.append(f'{src}: no anchor {link}')
for f in glob.glob(A + 'arch/**/*.md', recursive=True):
    for l in re.findall(r'\]\(([^)\s]+)\)', re.sub(r'```.*?```', '', open(f, encoding='utf-8').read(), flags=re.S)):
        if not re.match(r'[a-z]+:', l): check(f, os.path.dirname(f), l)
for f in glob.glob(A + 'epic/E[0-8]-*/tickets/*.md'):
    s = open(f, encoding='utf-8').read()
    if '\nstatus: "done"' in s: continue
    for l in json.loads(re.search(r'^arch_refs: (.*)$', s, re.M)[1]): check(f, A + 'arch', l)
print('\n'.join(b.replace(A, '') for b in bad) or 'all links resolve'); sys.exit(bool(bad))
