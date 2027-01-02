"""check_repo.py finds each fault it looks for. Run: python3 -I plugins/boss/tests/test_check_repo.py"""
import os, subprocess, sys, tempfile

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts', 'check_repo.py')
WEB = '---\nname: r\ntools: Read, WebFetch%s\n---\n'

with tempfile.TemporaryDirectory() as d:
    def write(path, text):
        os.makedirs(os.path.dirname(os.path.join(d, path)) or d, exist_ok=True)
        with open(os.path.join(d, path), 'w') as f:
            f.write(text)

    def run():
        r = subprocess.run([sys.executable, '-I', SCRIPT, '--root', d], capture_output=True, text=True, env={**os.environ, 'HOME': d})
        return r.returncode, r.stdout.strip().splitlines()

    subprocess.run(['git', 'init', '-q', d], check=True)
    write('README.md', 'see `plugins/a/skills/s/SKILL.md`, `a:s`, `plugins/<name>/x` and `other:thing`\n')
    write('plugins/a/skills/s/SKILL.md', 'x\n')
    write('plugins/a/agents/r.md', WEB % '')
    write('plugins/a/.mcp.json', '{"mcpServers": {"m": {"command": "npx", "args": ["-y", "@x/m@1.2.3"]}}}')
    assert run() == (0, ['0 problem(s)']), run()

    write('README.md', '`plugins/a/gone.md` and `a:gone`\n')
    write('plugins/a/agents/r.md', WEB % ', Bash')
    write('plugins/a/agents/b.md', '---\nname: b\n---\nload `researcher:browser`\n')
    write('plugins/a/.mcp.json', '{"mcpServers": {"m": {"command": "npx", "args": ["-y", "@x/m@latest"]}, "n": {"command": "uvx", "args": ["n"]}}}')
    write('context/p.md', 'call (416) ' + '867-5309\n')
    code, out = run()
    for want in ('gone.md does not exist', 'a:gone is not', 'r.md: reads the web and has Bash', 'b.md: reads the web and has no tools', 'm has no fixed', 'n has no fixed', 'context/p.md: holds personal'):
        assert any(want in line for line in out), (want, out)
    assert code == 1 and len(out) == 8, out
print('ok')
