"""Render every diagrams/*.mmd to a PNG with a white background, and big-picture.svg.

Edit a .mmd file, then run: python3 render.py [name ...]
Needs npx and Google Chrome (or set CHROME to a Chromium binary).
"""
import json, os, pathlib, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

D = pathlib.Path(__file__).resolve().parent
CHROME = os.environ.get('CHROME', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
MMDC = os.environ.get('MMDC', 'npx -y @mermaid-js/mermaid-cli').split()

with tempfile.TemporaryDirectory() as t:
    t = pathlib.Path(t)
    (t / 'p.json').write_text(json.dumps({'executablePath': CHROME}))
    (t / 'm.json').write_text(json.dumps({'theme': 'default', 'themeVariables': {'edgeLabelBackground': '#ffffff', 'clusterBkg': '#ffffff',
                                                                          'clusterBorder': '#94a3b8'}}))
    env = dict(os.environ, PUPPETEER_SKIP_DOWNLOAD='1')

    def render(f):
        subprocess.run([*MMDC, '-q', '-p', t / 'p.json', '-c', t / 'm.json', '-i', f, '-o', f.with_suffix('.png'),
                        '-b', 'white', '-s', '2'], check=True, env=env)
        print('ok', f.stem)

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(render, [f for f in sorted(D.glob('*.mmd')) if not sys.argv[1:] or f.stem in sys.argv[1:]]))
subprocess.run([sys.executable, D / 'big-picture.py'], check=True)
