"""Check every relative link and #anchor in epic/ and arch/, and the arch_refs of all tickets and epics (done ones too)."""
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
    if not a or not f.endswith('.md'): return
    found = C.setdefault(f, slugs(f))
    # 'decision-logs.md#adr-<n>' is the short form of boss:layout: the ADR heading must exist
    short = re.fullmatch(r'adr-\d{3}', a) and any(s.startswith(a + '-') for s in found)
    if a not in found and not short: bad.append(f'{src}: no anchor {link}')
files = [f for d in ('epic', 'arch') for f in glob.glob(A + d + '/**/*.md', recursive=True) if '/_v2/' not in f]
for f in files:
    s = open(f, encoding='utf-8').read()
    for l in re.findall(r'\]\(([^)\s]+)\)', re.sub(r'```.*?```', '', s, flags=re.S)):
        if not re.match(r'[a-z]+:', l): check(f, os.path.dirname(f), l)
    refs = re.search(r'^arch_refs: (.*)$', s, re.M)
    for l in json.loads(refs[1]) if refs and s.startswith('---') else []: check(f, A + 'arch', l)
print('\n'.join(b.replace(A, '') for b in bad)); print(f'{len(bad)} broken ({len(files)} files)'); sys.exit(bool(bad))
