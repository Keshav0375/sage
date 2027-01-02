"""Check what code can decide about the files of sage, so that no agent has to:
- each path and each `plugin:name` in a document exists
- each MCP server that a plugin downloads has a fixed version
- an agent that reads the web has a tool list, and no shell unless it is named below
- no tracked file holds personal data (the same check as sync_state.py)

Usage: python3 -I plugins/boss/scripts/check_repo.py [--root <sage>]   (exit 1 on any problem)
"""
import argparse, glob, json, os, re, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sync_state

PATH = re.compile(r'`((?:plugins|factory|context|memory|\.claude|\.claude-plugin)/[^`\s]+)`')
NAME = re.compile(r'`/?([a-z][a-z-]*:[a-z][a-z-]*)`')
# a page can give instructions, so an agent that reads pages and has a shell needs a reason here
WEB_AND_SHELL = {
    'researcher:skeptic': 'repeats measurements and reads papers with pdftotext',
    'sde:reader': 'reads code with git and doc pages',
    'sde:research-checker': 'checks claims against code and doc pages',
    'gimme-job:page-worker': 'open finding: remove Bash',
    'gimme-job:source-worker': 'open finding: remove Bash',
    'gimme-job:signal-worker': 'open finding: remove Bash',
    'gimme-job:evidence-worker': 'open finding: remove Bash',
}
NOT_PINNED = {'plugins/gimme-job/.mcp.json'}  # open finding: pin it
FIXTURES = {'plugins/gimme-job/tests/test_core.py'}  # invented personal data, to test the guard


def front(text, key):
    head = text.split('\n---', 1)[0]
    m = re.search(rf'^{key}:\s*(.*)$', head, re.M)
    return m and m[1]


def problems(root):
    os.chdir(root)
    files = [f for f in subprocess.run(['git', 'ls-files', '-z', '--cached', '--others', '--exclude-standard'], capture_output=True, text=True, check=True).stdout.split('\0') if f and os.path.exists(f)]
    known = set(files)
    for f in files:
        while '/' in f:
            f = f.rsplit('/', 1)[0]
            known.add(f)
    out, names, agents = [], set(), {}
    for base in glob.glob('plugins/*') + glob.glob('factory/*'):
        plugin = os.path.basename(base)
        names |= {f'{plugin}:{os.path.basename(os.path.dirname(s))}' for s in glob.glob(f'{base}/skills/*/SKILL.md')}
        for a in glob.glob(f'{base}/agents/*.md'):
            agents[f'{plugin}:{os.path.basename(a)[:-3]}'] = a
    names |= set(agents)
    ours = {n.split(':')[0] for n in names}

    for f in files:
        if f.endswith('.md') and (f.startswith(('plugins/', 'factory/', '.claude/')) or '/' not in f):
            with open(f) as h:
                text = h.read()
            for m in PATH.finditer(text):
                p = re.sub(r'[:#].*$', '', m[1]).rstrip('/')
                # a pattern, an example or a folder that is not in git
                if not re.search(r'[<{*$…]|\.\.\.|^context/\.runtime|^memory/', p) and p not in known:
                    out.append(f'{f}: {m[1]} does not exist')
            out += [f'{f}: {m[1]} is not a skill or an agent' for m in NAME.finditer(text) if m[1].split(':')[0] in ours and m[1] not in names]

    for f in files:
        if f.endswith('.mcp.json') and f not in NOT_PINNED:
            with open(f) as h:
                servers = json.load(h)
            for name, s in (servers.get('mcpServers') or servers).items():
                package = next((a for a in s.get('args', []) if not a.startswith('-')), '')
                if s.get('command') in ('npx', 'uvx') and not re.search(r'.(@|==)\d+\.\d+', package):
                    out.append(f'{f}: {name} has no fixed version')

    for name, f in agents.items():
        with open(f) as h:
            text = h.read()
        tools = front(text, 'tools')
        if 'researcher:browser' in text and not tools:
            out.append(f'{f}: reads the web and has no tools: line')
        if tools and re.search(r'\bWeb(Fetch|Search)\b|__exa__|browser_|COMPOSIO', tools) and re.search(r'\bBash\b', tools) and name not in WEB_AND_SHELL:
            out.append(f'{f}: reads the web and has Bash')

    own = sync_state.own_values(root)
    for f in files:
        with open(f, 'rb') as h:
            data = h.read()
        hit = any(v.search(data.decode('utf-8', 'replace')) for v in own) if f in FIXTURES else sync_state.personal(data, own)
        if hit:
            out.append(f'{f}: holds personal data')
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..')))
    found = problems(ap.parse_args().root)
    print('\n'.join([*found, f'{len(found)} problem(s)']))
    sys.exit(1 if found else 0)
