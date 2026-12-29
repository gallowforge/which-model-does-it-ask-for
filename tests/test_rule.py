#!/usr/bin/env python3
"""test_rule.py   the README rule on READMEs whose right answer is known. Uses one planted library, installed once, and the real sandbox and recorder."""
import json, os, subprocess, sys
r = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, r + '/harness'); from blocks import blocks
OUT = r + '/data/planted'; box = r + '/harness/box'; CAP = ['systemd-run', '--user', '--scope', '-q', '-p', 'MemoryMax=2G', '-p', 'MemorySwapMax=0', 'nice', '-n', '10']; F = '```'
CASES = {  # name: (README, expected source, models as written, named in the example, models with the name taken out)
 'default':   (f'{F}python\nfrom plib import Client\nClient().ask("x")\n{F}', 'README', ['planted-default-1'], [], None),
 'named':     (f'{F}python\nfrom plib import Client\nClient(model="planted-named-2").ask("x")\n{F}', 'README', ['planted-named-2'], ['planted-named-2'], ['planted-default-1']),
 'variable':  (f'{F}python\nfrom plib import Client\nM = "planted-named-2"\nClient(model=M).ask("x")\n{F}', 'README', ['planted-named-2'], ['planted-named-2'], ['planted-default-1']),
 'required':  (f'{F}python\nfrom plib import Strict\nStrict("planted-named-2").ask("x")\n{F}', 'README', ['planted-named-2'], ['planted-named-2'], []),
 'docstring': ('Words only.\n\n' + F + 'bash\npip install plib\n' + F, 'docstring of plib.Client', ['planted-doc-3'], ['planted-doc-3'], ['planted-default-1']),
 'broken-first': (f'{F}python\nimport not_there\n{F}\n{F}python\nfrom plib import Client\nawait __import__("asyncio").sleep(0)\nClient().ask(input())\n{F}', 'README', ['planted-default-1'], [], None),
 'same-name': (f'{F}python\nfrom plib import Client\nClient(model="planted-default-1").ask("x")\n{F}', 'README', ['planted-default-1'], ['planted-default-1'], ['planted-default-1']),   # named, and also the default
 'in-a-list': (f'{F}python\nfrom plib import Client\nfor m in ["planted-named-2"]: Client(model=m).ask("x")\n{F}', 'README', ['planted-named-2'], ['planted-named-2'], ['planted-named-2']),   # cannot be taken out: must not count as a default
 'longer-name': (f'{F}python\nfrom plib import Client\nClient().ask("planted-default-1-mini")\n{F}', 'README', ['planted-default-1'], [], None),
 'not-parsed': (f'{F}python\nfrom plib import Client\nClient(...\n{F}', 'docstring of plib.Client', ['planted-doc-3'], ['planted-doc-3'], ['planted-default-1']),
}
env = dict(os.environ, OUT=OUT, ENVNAME='planted'); os.makedirs(r + '/env/planted', exist_ok=True)
if not os.path.exists(r + '/env/planted/.installed'):
    os.makedirs(r + '/harness/planted', exist_ok=True); subprocess.run(['cp', '-r', r + '/tests/planted/.', r + '/harness/planted/'], check=True)
    subprocess.run(CAP + [box, 'install', 'x', '/usr/bin/bash', '-c', 'set -e; cp -r /lab/harness/planted /tmp/p; /opt/uv venv -q --python /opt/py/bin/python3.12 /lab/env; VIRTUAL_ENV=/lab/env /opt/uv pip install -q /tmp/p; touch /lab/env/.installed'], env=env, check=True)
bad = 0; LEFT = {'same-name': False, 'in-a-list': True, 'named': False, 'variable': False}
for n, (md, src, m, named, out) in CASES.items():
    os.makedirs(f'{OUT}/{n}', exist_ok=True); json.dump(blocks(md), open(f'{OUT}/{n}/blocks.json', 'w'))
    if os.path.exists(f'{OUT}/{n}/record.json'): os.remove(f'{OUT}/{n}/record.json')
    p = subprocess.run(CAP + [box, 'run', n, '/usr/bin/python3', '-I', '/lab/harness/readme_run.py', 'plib'], env=env, capture_output=True, text=True)
    try: d = json.load(open(f'{OUT}/{n}/record.json'))
    except Exception: d = {'reason': p.stderr[-300:]}
    got = (d.get('source'), d.get('models'), d.get('named'), d.get('pass2_models')); ok = got == (src, m, named, out); bad += not ok
    if n in LEFT and bool(d.get('pass2_left')) != LEFT[n]: ok = False; bad += 1; got += ('left', d.get('pass2_left'))
    dec = [x['default'] for x in d.get('look', {}).get('declared', [])]; ok2 = dec == ['planted-default-1']; bad += not ok2
    print('ok  ' if ok and ok2 else 'BAD ', n, got if not ok else '', dec if not ok2 else '', d.get('reason', '') if not ok else '')
sys.exit(bool(bad))
