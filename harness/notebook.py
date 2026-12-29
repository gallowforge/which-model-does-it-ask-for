"""notebook.py BLOCKS.json [WITHOUT ...]   runs the blocks one after the other in one process and one namespace, like a notebook. A block that fails does not stop the next one.
With WITHOUT (model strings, as recorded in the first pass): every string literal that holds it is taken out where it stands as an argument of a call,
or as a value in a dict; a variable that was given that literal counts as the literal. Nothing else changes."""
import ast, asyncio, json, os, re, signal, sys, traceback
B = json.load(open(sys.argv[1])); W = sys.argv[2:]
FLAG = ast.PyCF_ALLOW_TOP_LEVEL_AWAIT; names = set(); removed = []
def holds(n):
    return isinstance(n, ast.Constant) and isinstance(n.value, str) and len(n.value) < 120 and any(n.value == w or n.value.endswith(('/' + w, ':' + w)) for w in W) or isinstance(n, ast.Name) and n.id in names
class Out(ast.NodeTransformer):
    def visit_Assign(self, n):
        self.generic_visit(n)
        if holds(n.value): names.update(t.id for t in n.targets if isinstance(t, ast.Name))
        return n
    def visit_Call(self, n):
        self.generic_visit(n); k = [x for x in n.keywords if not (x.arg and holds(x.value))]; a = [x for x in n.args if not holds(x)]
        if len(k) != len(n.keywords) or len(a) != len(n.args): removed.append(ast.unparse(n.func))
        n.keywords, n.args = k, a; return n
    def visit_Dict(self, n):
        self.generic_visit(n); p = [(k, v) for k, v in zip(n.keys, n.values) if not holds(v)]
        if len(p) != len(n.keys): removed.append('dict')
        n.keys, n.values = [k for k, _ in p], [v for _, v in p]; return n
def left(t):
    """How often one of the names still stands in the changed block: in a string of any length, or behind a variable that is still read. The value of a plain assignment does not count, its reading does."""
    skip = {id(n.value) for n in ast.walk(t) if isinstance(n, ast.Assign) and all(isinstance(x, ast.Name) for x in n.targets) and holds(n.value)}
    word = [re.compile(r'(?<![\w.-])' + re.escape(w) + r'(?![\w-]|\.\w)') for w in W]
    return sum(isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in skip and any(x.search(n.value) for x in word) or isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id in names for n in ast.walk(t))
class Late(BaseException): pass
def late(*a): raise Late('no end within the time for one block')
signal.signal(signal.SIGALRM, late)
import types
main = types.ModuleType('__main__'); sys.modules['__main__'] = main; ns = main.__dict__; ns['__file__'] = '/tmp/w/readme.py'; loop = None
os.makedirs('/tmp/w', exist_ok=True); os.chdir('/tmp/w')
for i, b in enumerate(B):
    print('@block', i, 'line', b['line'], flush=True, file=sys.stderr)
    if not b['parses']: print('@fail', i, 'does not parse', flush=True, file=sys.stderr); continue
    try:
        t = compile(b['src'], 'readme:%d' % b['line'], 'exec', FLAG | ast.PyCF_ONLY_AST)
        if W: t = ast.fix_missing_locations(Out().visit(t)); print('@left', left(t), flush=True, file=sys.stderr)
        code = compile(t, 'readme:%d' % b['line'], 'exec', FLAG); signal.alarm(25)
        r = eval(code, ns)
        if asyncio.iscoroutine(r): loop = loop or asyncio.new_event_loop(); loop.run_until_complete(r)
        signal.alarm(0); print('@done', i, flush=True, file=sys.stderr)
    except BaseException as x:
        signal.alarm(0); print('@fail', i, type(x).__name__ + ': ' + str(x).replace('\n', ' ')[:300], flush=True, file=sys.stderr)
print('@removed', json.dumps(removed), flush=True, file=sys.stderr)
os._exit(0)
