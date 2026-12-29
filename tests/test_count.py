#!/usr/bin/env python3
"""test_count.py   the runner itself: a normal package, one that eats memory, one that does not exist, one whose build wants another host, and a kill in the middle. Small public packages with planted READMEs."""
import json, os, shutil, signal, subprocess, sys, time
r = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = 'planted-count'; D = f'{r}/data/planted/readmes'; os.makedirs(D, exist_ok=True); O = f'{r}/out/{P}'; bad = 0
if os.path.isdir(O) and os.path.realpath(O) == O: shutil.rmtree(O)          # made by an earlier run of this test
F = '```'; ask = 'import os, json, urllib.request as u\nu.urlopen(u.Request(os.environ["OPENAI_BASE_URL"] + "/chat/completions", json.dumps({"model": "planted-%s"}).encode(), {"Content-Type": "application/json"}))'
C = {'iniconfig': ('2.1.0', ask % 'one'), 'six': ('1.17.0', 'x = []\nwhile True: x.append(bytearray(b"1") * 50_000_000)'), 'toml': ('99.99', ask % 'none'), 'pluggy': ('1.6.0', 'import time\ntime.sleep(8)\n' + ask % 'slow'), 'tomli': ('2.2.1', ask % 'last')}
for n, (v, s) in C.items(): json.dump({'name': n, 'version': v, 'requires': 'x', 'description': f'{F}python\n{s}\n{F}'}, open(f'{D}/{n}.json', 'w'))
go = lambda: subprocess.Popen([sys.executable, r + '/harness/count.py', P, *C], env=dict(os.environ, READMES=D), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, start_new_session=True)
def say(ok, n, x=''): global bad; bad += not ok; print('ok  ' if ok else 'BAD ', n, '' if ok else x)
p = go(); t = time.time()
while not os.path.exists(f'{r}/env/{P}/pluggy/.installed') and time.time() - t < 80: time.sleep(.1)
time.sleep(2); os.killpg(p.pid, signal.SIGKILL); say(not os.path.exists(f'{O}/pluggy/record.json'), 'killed in the middle of the fourth package: it has no record', os.listdir(O))
before = {n: open(f'{O}/{n}/record.json').read() for n in ('iniconfig', 'six', 'toml')}
q = go(); out, _ = q.communicate(timeout=100); say(q.returncode == 0 and 'ALL DONE 5' in out, 'the same command goes on and ends', out)
R = {n: json.load(open(f'{O}/{n}/record.json')) for n in C}
say(all(open(f'{O}/{n}/record.json').read() == b for n, b in before.items()), 'the finished ones were not run again')
say(R['iniconfig']['models'] == ['planted-one'] and R['iniconfig']['net']['interfaces'] == ['lo'], 'normal package', R['iniconfig'])
say(R['six'].get('reason') == 'over 4 GB of memory' and R['six']['models'] == [], 'the memory limit is named as the reason', R['six'].get('reason'))
say(R['toml']['reason'].startswith('install failed: ') and '99.99' in R['toml']['reason'], 'a failed install keeps its message', R['toml']['reason'])
say(R['pluggy']['models'] == ['planted-slow'] and R['tomli']['models'] == ['planted-last'], 'the killed one and the one after it', out)
say(all(os.path.exists(f'{O}/{n}/freeze.txt') for n in C if n != 'toml') and not os.listdir(f'{r}/env/{P}'), 'environments removed, lists of versions kept', os.listdir(f'{r}/env/{P}'))
sys.exit(bool(bad))
