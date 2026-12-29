#!/usr/bin/env python3
"""count.py PASS [NAME...]   installs each package at its frozen version (Python 3.12) and runs its own examples. One at a time, capped, in the sandbox.
Without names: the whole start list, group A and then group B, in the order of the ranks. PASS is a folder name: records go to out/PASS/NAME/, environments to env/PASS/NAME/.
A package with a record is skipped, so the same command goes on after an interruption. The environment is removed once the record stands; its list of versions is kept (freeze.txt).
Exit 0: every package has a record. 75: stopped, no record written for the package at hand (disk, or the index did not answer); the same command goes on."""
import csv, json, os, re, shutil, subprocess, sys, time
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.dirname(here); sys.path.insert(0, here)
from blocks import blocks
PASS, names = sys.argv[1], sys.argv[2:]; assert re.fullmatch(r'[a-z0-9-]+', PASS)
READMES = os.environ.get('READMES', root + '/data/readme')   # another folder only in tests/test_count.py
OUT, ENV = f'{root}/out/{PASS}', f'{root}/env/{PASS}'; box = here + '/box'; SLICE = 'retire-count.slice'
if not names:
    L = [x for x in csv.DictReader(open(root + '/data/start-list.tsv'), delimiter='\t') if x['group'] in 'AB']; names = [x['package'] for x in sorted(L, key=lambda x: (x['group'], int(x['rank'])))]
def capped(tag, cmd, limit, **k):
    """Runs cmd under 4 GB. Returns (exit code or None for 'time', stdout, stderr, whether the memory limit ended it)."""
    u = f'retire-{os.getpid()}-{tag}.scope'; full = ['systemd-run', '--user', '--scope', '-q', '--slice', SLICE, '--unit', u, '-p', 'MemoryMax=4G', '-p', 'MemorySwapMax=0', 'nice', '-n', '10', *cmd]
    try: p = subprocess.run(full, timeout=limit, text=True, errors='replace', stdin=subprocess.DEVNULL, **k); code, o, e = p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired: code, o, e = None, '', ''
    res = subprocess.run(['systemctl', '--user', 'show', '-p', 'Result', '--value', u], capture_output=True, text=True).stdout.strip()
    subprocess.run(['systemctl', '--user', 'reset-failed', u], capture_output=True); return code, o or '', e or '', res == 'oom-kill'
def write(rec, d):
    with open(rec + '.new', 'w') as f: json.dump(d, f, indent=1)
    os.replace(rec + '.new', rec)
def clean(name):
    """Removes env/PASS/NAME, which only this program makes."""
    e = f'{ENV}/{name}'; real = os.path.realpath(e)
    if os.path.isdir(e) and not os.path.islink(e) and real == e and os.path.dirname(real) == os.path.realpath(ENV): shutil.rmtree(e)
def stop(why): print('STOPPED:', why, flush=True); sys.exit(75)
for i, name in enumerate(names):
    o = f'{OUT}/{name}'; rec = o + '/record.json'
    if os.path.exists(rec) and 'install_s' in json.load(open(rec)): clean(name); continue      # finished; install_s is written last
    if os.path.exists(rec): os.remove(rec)
    free = shutil.disk_usage(root).free / 1e9
    if free < 40: stop(f'{free:.0f} GB free on the disk')
    d = json.load(open(f'{READMES}/{name}.json')); os.makedirs(o, exist_ok=True); B = blocks(d['description']); json.dump(B, open(o + '/blocks.json', 'w'), indent=1); t = time.time()
    env = dict(os.environ, OUT=OUT, ENVNAME=f'{PASS}/{name}'); ex = '' if d['requires'] != '-' else '[' + d.get('extra_names', '') + ']'; bare = {'blocks': len(B), 'source': None, 'models': [], 'when': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}
    def none(why):
        write(rec, dict(bare, reason=why, install_s=round(time.time() - t), run_s=0)); clean(name); print(f'{i + 1:3}/{len(names)} {name:28} {time.time() - t:4.0f}s {why[:200]!r}', flush=True)
    if not os.path.exists(f'{ENV}/{name}/.installed'):
        ways = o + '/ways-out.tsv'
        if os.path.exists(ways): os.remove(ways)
        sh = f'set -e; [ -x /lab/env/bin/python ] || /opt/uv venv -q --python /opt/py/bin/python3.12 /lab/env; export VIRTUAL_ENV=/lab/env; /opt/uv pip install -q  "{name}{ex if ex != "[]" else ""}=={d["version"]}"; /opt/uv pip freeze > /lab/env/freeze.txt; touch /lab/env/.installed'
        with open(o + '/install.log', 'w') as f: code, _, _, oom = capped(f'install-{i}', [box, 'install', name, '/usr/bin/bash', '-c', sh], 300, stdout=f, stderr=subprocess.STDOUT, env=env)
        if code != 0:
            W = [l.split('\t') for l in open(ways, errors='replace').read().split('\n') if l.count('\t') == 3] if os.path.exists(ways) else []
            if any(w[1] == 'refused' and w[3].startswith('NO ANSWER') for w in W): stop(f'{name}: the package index did not answer: {[w[2:] for w in W if w[3].startswith("NO ANSWER")][:2]}')
            m = open(o + '/install.log', errors='replace').read().strip()[-600:]; ref = sorted({w[2] for w in W if w[1] == 'refused'})
            none('install failed: over 4 GB of memory' if oom else 'install failed: over 300 seconds' if code is None else ('install failed, asked for a host other than the package index: ' + ', '.join(ref[:4]) + ' | ' if ref else 'install failed: ') + m); continue
    size = int(subprocess.run(['du', '-sm', f'{ENV}/{name}'], capture_output=True, text=True).stdout.split()[0]); shutil.copy(f'{ENV}/{name}/freeze.txt', o + '/freeze.txt')
    if size > 5000: none(f'larger than 5 GB installed: {size} MB'); continue
    ti = time.time() - t
    code, so, se, oom = capped(f'run-{i}', [box, 'run', name, '/usr/bin/python3', '-I', '/lab/harness/readme_run.py', name], 400, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)
    try: r = json.load(open(rec))
    except (OSError, ValueError): r = dict(bare, reason='over 4 GB of memory' if oom else 'run: over 400 seconds' if code is None else 'harness: ' + se[-300:])
    r.update(when=bare['when'], memory_limit_hit=oom, installed_mb=size, install_s=round(ti), run_s=round(time.time() - t - ti)); write(rec, r); clean(name)
    print(f'{i + 1:3}/{len(names)} {name:28} {ti:4.0f}s {r["run_s"]:3}s {len(B):2} blocks | {(so.strip() or r.get("reason", ""))[:420]}', flush=True)
print('ALL DONE', len(names), flush=True)
