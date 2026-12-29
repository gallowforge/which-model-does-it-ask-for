"""blocks.py   the Python examples of a README, in the order in which they stand. No choice is made here by a person.
Taken: fenced blocks tagged python, py, python3, py3, pycon or ipython; fenced blocks without a tag that parse as Python and hold an import;
the same in reStructuredText (code-block, code). Prompts (>>>, ...) are taken off. A block that does not parse is kept and marked, never repaired."""
import ast, re, textwrap
TAGS = {'python', 'py', 'python3', 'py3', 'pycon', 'ipython'}
FLAG = ast.PyCF_ALLOW_TOP_LEVEL_AWAIT
def parses(s):
    try: compile(s, 'x', 'exec', FLAG | ast.PyCF_ONLY_AST); return True
    except (SyntaxError, ValueError): return False
def clean(s):
    s = textwrap.dedent(s)
    if re.search(r'^>>> ?', s, re.M): s = '\n'.join(l[4:] for l in s.split('\n') if l.startswith(('>>>', '...')))
    return s.strip('\n')
def blocks(text):
    out, L, i = [], (text or '').replace('\r\n', '\n').split('\n'), 0
    while i < len(L):
        m = re.match(r'^([ \t>]*)(`{3,}|~{3,})[ \t]*\{?\.?([\w+-]*)', L[i]); r = re.match(r'^([ \t]*)\.\. (?:code-block|code|sourcecode)::[ \t]*(\w*)', L[i])
        if m:
            j = i + 1
            while j < len(L) and not re.match(r'^[ \t>]*' + re.escape(m[2]) + r'`*~*[ \t]*$', L[j]): j += 1
            tag, src, line = m[3].lower(), clean('\n'.join(L[i + 1:j])), i + 1; i = j + 1
        elif r:
            j = i + 1; ind = len(r[1])
            while j < len(L) and (not L[j].strip() or len(L[j]) - len(L[j].lstrip()) > ind): j += 1
            body = [l for l in L[i + 1:j] if not re.match(r'^\s+:\w[\w-]*:', l)]
            tag, src, line = r[2].lower(), clean('\n'.join(body)), i + 1; i = j
        else: i += 1; continue
        ok = parses(src)
        if tag in TAGS or (not tag and ok and re.search(r'^\s*(?:from|import) \w', src, re.M)): out.append({'line': line, 'tag': tag, 'parses': ok, 'src': src})
    return out
