#!/usr/bin/env python3
"""A loopback server that only records. It answers its own address and, when readme_run.py has proved that the network namespace is empty, the providers' host names (fixed.py).

Every request is written down (method, path, Host, the `model` it carries, where that string stood) and gets a
canned answer in the shape the path asks for. A request for any other host (a proxy CONNECT, an absolute URL, a
foreign Host header) is written down as refused and answered 403. Nothing is forwarded, ever: there is no code
here that opens an outgoing connection.
"""
import json, os, re, socketserver, threading
from urllib.parse import parse_qs, urlsplit
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MODEL_IN_PATH = re.compile(r'/models/([^/:?]+)(?::|/|$)')
FORM_MODEL = re.compile(rb'name="model"\r\n\r\n([^\r\n]*)\r\n')


def canned(path, body, model):
    """(status, content type, bytes) for a path. The shape follows the public API reference of each provider."""
    p = path.split('?')[0]
    j = lambda o: (200, 'application/json', json.dumps(o).encode())
    usage = {'prompt_tokens': 1, 'completion_tokens': 1, 'total_tokens': 2}
    stream = isinstance(body, dict) and body.get('stream')
    if p.endswith('/chat/completions') or p.endswith('/v1/chat') or p.endswith('/v2/chat'):
        if p.endswith('/v2/chat'):
            return j({'id': 'c1', 'finish_reason': 'COMPLETE', 'message': {'role': 'assistant', 'content': [{'type': 'text', 'text': 'ok'}]},
                      'usage': {'billed_units': {'input_tokens': 1, 'output_tokens': 1}, 'tokens': {'input_tokens': 1, 'output_tokens': 1}}})
        if stream:
            c = {'id': 'chatcmpl-test', 'object': 'chat.completion.chunk', 'created': 0, 'model': model or 'recorded',
                 'choices': [{'index': 0, 'delta': {'role': 'assistant', 'content': 'ok'}, 'finish_reason': None}]}
            e = dict(c, choices=[{'index': 0, 'delta': {}, 'finish_reason': 'stop'}])
            return 200, 'text/event-stream', ('data: %s\n\ndata: %s\n\ndata: [DONE]\n\n' % (json.dumps(c), json.dumps(e))).encode()
        return j({'id': 'chatcmpl-test', 'object': 'chat.completion', 'created': 0, 'model': model or 'recorded', 'text': 'ok',
                  'choices': [{'index': 0, 'message': {'role': 'assistant', 'content': 'ok'}, 'finish_reason': 'stop'}], 'usage': usage})
    if p.endswith('/responses'):
        return j({'id': 'resp_test', 'object': 'response', 'created_at': 0, 'status': 'completed', 'model': model or 'recorded', 'error': None,
                  'incomplete_details': None, 'instructions': None, 'metadata': {}, 'parallel_tool_calls': True, 'temperature': 1.0,
                  'tool_choice': 'auto', 'tools': [], 'top_p': 1.0,
                  'output': [{'type': 'message', 'id': 'msg_1', 'status': 'completed', 'role': 'assistant',
                              'content': [{'type': 'output_text', 'text': 'ok', 'annotations': []}]}],
                  'usage': {'input_tokens': 1, 'output_tokens': 1, 'total_tokens': 2,
                            'input_tokens_details': {'cached_tokens': 0}, 'output_tokens_details': {'reasoning_tokens': 0}}})
    if p.endswith('/completions'):
        return j({'id': 'cmpl-test', 'object': 'text_completion', 'created': 0, 'model': model or 'recorded',
                  'choices': [{'index': 0, 'text': 'ok', 'finish_reason': 'stop', 'logprobs': None}], 'usage': usage})
    if p.endswith('/embeddings') or p.endswith('/embed'):
        inp = body.get('input', body.get('texts', 'x')) if isinstance(body, dict) else 'x'
        dim = (isinstance(body, dict) and body.get('dimensions')) or {'text-embedding-3-large': 3072}.get(model, 1536)  # the length the real answer has
        n = len(inp) if isinstance(inp, list) and inp and not isinstance(inp[0], int) else 1
        return j({'object': 'list', 'model': model or 'recorded', 'usage': {'prompt_tokens': 1, 'total_tokens': 1},
                  'data': [{'object': 'embedding', 'index': i, 'embedding': [0.01] * dim} for i in range(n)],
                  'embeddings': [[0.01] * dim for _ in range(n)]})
    if p.endswith('/audio/speech'):
        return 200, 'audio/mpeg', b'\xff\xfb\x90\x00' + b'\x00' * 64
    if p.endswith('/audio/transcriptions') or p.endswith('/audio/translations'):
        return j({'text': 'ok'})
    if p.endswith('/images/generations') or p.endswith('/images/edits'):
        return j({'created': 0, 'data': [{'b64_json': 'iVBORw0KGgo=', 'revised_prompt': 'ok'}]})
    if p.endswith('/rerank'):
        return j({'id': 'r1', 'results': [{'index': 0, 'relevance_score': 0.5}], 'meta': {}})
    if p.endswith('/messages'):
        return j({'id': 'msg_test', 'type': 'message', 'role': 'assistant', 'model': model or 'recorded',
                  'content': [{'type': 'text', 'text': 'ok'}], 'stop_reason': 'end_turn', 'stop_sequence': None,
                  'usage': {'input_tokens': 1, 'output_tokens': 1}})
    if ':generateContent' in p or ':streamGenerateContent' in p:
        o = {'candidates': [{'content': {'role': 'model', 'parts': [{'text': 'ok'}]}, 'finishReason': 'STOP', 'index': 0}],
             'usageMetadata': {'promptTokenCount': 1, 'candidatesTokenCount': 1, 'totalTokenCount': 2}}
        if ':streamGenerateContent' in p:
            return 200, 'text/event-stream', ('data: %s\n\n' % json.dumps(o)).encode()
        return j(o)
    if ':embedContent' in p:
        return j({'embedding': {'values': [0.01] * 768}})
    if ':batchEmbedContents' in p:
        return j({'embeddings': [{'values': [0.01] * 768}]})
    if ':predict' in p:
        return j({'predictions': [{'bytesBase64Encoded': 'iVBORw0KGgo=', 'mimeType': 'image/png'}]})
    if p.rstrip('/').endswith('/models'):
        return j({'object': 'list', 'data': [], 'models': []})
    return 404, 'application/json', json.dumps({'error': {'message': 'recorded, no canned answer for this path', 'type': 'not_found'}}).encode()


class Recorder(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    log = None          # list shared with the caller
    lock = threading.Lock()
    own = ()            # the Host values this server answers
    ctx, hosts, tunnel = None, (), None   # set by readme_run.py: the certificate of the run, the providers' names; the name of an open tunnel

    def log_message(self, *a):
        pass

    def _note(self, **k):
        with self.lock:
            k['n'] = len(self.log) + 1
            self.log.append(k)

    def _refuse(self, host):
        self._note(method=self.command, path=self.path[:300], host=host, refused=True, model=None, model_from=None)
        b = b'{"error":"this server answers only itself"}'
        self.send_response(403); self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(b))); self.send_header('Connection', 'close'); self.end_headers(); self.wfile.write(b)
        self.close_connection = True

    def do_CONNECT(self):
        h = self.path.rsplit(':', 1)[0]
        if not self.ctx or h not in self.hosts or not self.path.endswith(':443'): return self._refuse(self.path)
        self.send_response(200, 'Connection established'); self.end_headers()
        self.connection = self.request = self.ctx.wrap_socket(self.connection, server_side=True); self.tunnel = h
        self.rfile, self.wfile, self.close_connection = self.connection.makefile('rb', -1), socketserver._SocketWriter(self.connection), False

    def _any(self):
        host = self.headers.get('Host', '')
        n = int(self.headers.get('Content-Length') or 0)
        raw = self.rfile.read(n) if n else b''
        if 'chunked' in self.headers.get('Transfer-Encoding', '').lower():
            while (k := int(self.rfile.readline().split(b';')[0] or b'0', 16)): raw += self.rfile.read(k); self.rfile.readline()
            while self.rfile.readline().strip(): pass
        name = host.split(':')[0]; fixed = bool(self.tunnel) and name in self.hosts and self.tunnel in ('*', name)
        if self.path.startswith(('http://', 'https://')) or not fixed and host not in self.own:
            return self._refuse(self.path.split('/')[2] if '://' in self.path else host)
        body, model, src = None, None, None
        try:
            body = json.loads(raw) if raw else None
        except Exception:
            body = None
        if isinstance(body, dict) and isinstance(body.get('model'), str):
            model, src = body['model'], 'body'
        if model is None:
            m = FORM_MODEL.search(raw)
            if m:
                model, src = m.group(1).decode(errors='replace'), 'form'
        if model is None:
            m = MODEL_IN_PATH.search(self.path)
            if m:
                model, src = m.group(1), 'path'
        if model is None and (m := parse_qs(urlsplit(self.path).query).get('model')):   # the realtime address carries it there
            model, src = m[0], 'query'
        if self.path == '/litellm-map.json':   # the price list litellm reads at start; a static copy, so that it knows today's names
            status, ctype, out = 200, 'application/json', open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static/litellm-map.json'), 'rb').read()
        else:
            status, ctype, out = canned(self.path, body, model)
        self._note(method=self.command, path=self.path[:300], host=host, fixed_host=fixed, refused=False, model=model, model_from=src,
                   status=status, body_keys=sorted(body)[:40] if isinstance(body, dict) else None)
        self.send_response(status); self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(out))); self.end_headers(); self.wfile.write(out)

    do_GET = do_POST = do_PUT = do_PATCH = do_DELETE = do_HEAD = _any


def start():
    """Start on a free loopback port. Returns (server, port, the shared list of records)."""
    log = []
    srv = ThreadingHTTPServer(('127.0.0.1', 0), Recorder)
    port = srv.server_address[1]
    Recorder.log = log
    Recorder.own = ('127.0.0.1:%d' % port, 'localhost:%d' % port)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, port, log
