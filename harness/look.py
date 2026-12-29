"""look.py NAME   run by the library's own Python, in the sandbox. Reads what the installed release says about itself; calls nothing.
own modules  the shortest packages in the release's file list that have an __init__.py, or single modules at the top
public       the names in __all__ of such a module, in that order; without __all__, the names without an underscore that are defined in the package
docs         the docstrings of these objects that hold Python examples, in the same order
declared     parameters of these objects (or fields, for pydantic) called model, *_model, model_name or model_id whose default is a string; and class
             attributes called DEFAULT_MODEL, DEFAULT_*_MODEL or DEFAULT_MODEL_* (any case, a leading underscore allowed) that hold a string"""
import contextlib, importlib, importlib.metadata as M, inspect, io, json, re, sys
sys.path.insert(0, '/lab/harness')
from blocks import blocks
P = re.compile(r'^(?:\w+_)?model(?:_name|_id)?$'); C = re.compile(r'^_?default_(?:\w+_)?model(?:_\w+)?$', re.I); files = [str(f) for f in M.distribution(sys.argv[1]).files or []]
pk = sorted({f[:-12] for f in files if f.endswith('/__init__.py') and '.' not in f.split('/')[0]}, key=lambda s: (s.count('/'), s))
own = [p for p in pk if not any(p.startswith(q + '/') for q in pk)] + [f[:-3] for f in files if '/' not in f and f.endswith('.py')]
own = [p.replace('/', '.') for p in own if p.split('/')[0] not in ('tests', 'test', 'examples', 'docs')]
docs, dec, err, n = [], [], [], 0
with contextlib.redirect_stdout(io.StringIO()):
    for m in own:
        try: mod = importlib.import_module(m)
        except BaseException as x: err.append(f'{m}: {type(x).__name__}: {str(x)[:200]}'); continue
        seen = set()
        names = list(getattr(mod, '__all__', None) or [k for k in dir(mod) if not k.startswith('_')])
        d = blocks(mod.__doc__ or '')
        if d: docs.append({'object': m, 'blocks': d})
        for k in names:
            try: o = getattr(mod, k)
            except BaseException: continue
            if not (inspect.isclass(o) or inspect.isroutine(o)) or id(o) in seen: continue
            if not str(getattr(o, '__module__', '') or '').startswith(m): continue
            seen.add(id(o)); n += 1
            t = inspect.cleandoc(o.__doc__ or ''); d = blocks(t)
            if not d and '>>> ' in t: d = blocks('```pycon\n' + '\n'.join(l.strip() for l in t.split('\n') if l.strip().startswith(('>>>', '...'))) + '\n```')
            if d: docs.append({'object': f'{m}.{k}', 'blocks': d})
            got = {}
            for f, v in (getattr(o, 'model_fields', None) or {}).items() if inspect.isclass(o) and isinstance(getattr(o, 'model_fields', None), dict) else []:
                q = getattr(v, 'default', None)
                if getattr(v, 'default_factory', None):
                    try: q = v.default_factory()
                    except BaseException: q = None
                got[f] = q
            try:
                for f, v in inspect.signature(o).parameters.items(): got.setdefault(f, v.default)
            except BaseException: pass
            for f, v in got.items():
                v = getattr(v, 'value', v)
                if P.match(f) and isinstance(v, str) and v: dec.append({'object': f'{m}.{k}', 'parameter': f, 'default': v})
            for f in dir(o) if inspect.isclass(o) else []:
                if not C.match(f): continue
                try: v = getattr(o, f)
                except BaseException: continue
                v = getattr(v, 'value', v)
                if isinstance(v, str) and v: dec.append({'object': f'{m}.{k}', 'parameter': f, 'default': v})
json.dump({'own': own, 'public': n, 'errors': err, 'docs': docs, 'declared': dec}, open('/tmp/look.json', 'w'))
