"""fixed.py   the recorder under the providers' real host names. Only for a network namespace that holds nothing but its own loopback: prove() stops the run otherwise.
A CA is made for this run in the sandbox's own /tmp, which is memory and ends with the run; only the programs of this sandbox are told to trust it.
names()  the only name server of the namespace: writes down every lookup; a provider's name gets 127.0.0.1, any other name gets 'no such name'.
tls443() the recorder on port 443, for clients that do not use the proxy setting. The proxy way (CONNECT) is in server.py."""
import os, socket, ssl, struct, subprocess, threading
HOSTS = ('api.openai.com', 'api.anthropic.com', 'generativelanguage.googleapis.com', 'api.cohere.com', 'api.cohere.ai', 'api.mistral.ai'); D = '/tmp/ca'
def prove():
    dev = [l.split(':')[0].strip() for l in open('/proc/net/dev').read().split('\n')[2:] if ':' in l]; routes = [l for l in open('/proc/net/route').read().split('\n')[1:] if l.strip()]
    if dev != ['lo'] or routes: raise SystemExit(f'not an empty network namespace: {dev} {routes}')
    return {'namespace': os.readlink('/proc/self/ns/net'), 'interfaces': dev, 'routes': len(routes)}
def make_ca():
    os.makedirs(D, mode=0o700, exist_ok=True); run = lambda *a: subprocess.run(['/usr/bin/openssl', *a], cwd=D, check=True, capture_output=True)
    new = ('-newkey', 'ec', '-pkeyopt', 'ec_paramgen_curve:prime256v1', '-nodes')
    run('req', '-x509', *new, '-keyout', 'ca.key', '-out', 'ca.pem', '-days', '2', '-subj', '/CN=recorder of one run', '-addext', 'basicConstraints=critical,CA:TRUE', '-addext', 'keyUsage=critical,keyCertSign')
    run('req', *new, '-keyout', 'leaf.key', '-out', 'leaf.csr', '-subj', '/CN=recorder')
    open(D + '/ext', 'w').write('basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature\nextendedKeyUsage=serverAuth\nauthorityKeyIdentifier=keyid\nsubjectAltName=' + ','.join('DNS:' + h for h in HOSTS) + '\n')
    run('x509', '-req', '-in', 'leaf.csr', '-CA', 'ca.pem', '-CAkey', 'ca.key', '-CAcreateserial', '-out', 'leaf.pem', '-days', '2', '-extfile', 'ext'); os.remove(D + '/ca.key')
    c = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); c.load_cert_chain(D + '/leaf.pem', D + '/leaf.key'); return c
TRUST = {k: D + '/ca.pem' for k in ('SSL_CERT_FILE', 'REQUESTS_CA_BUNDLE', 'CURL_CA_BUNDLE', 'NODE_EXTRA_CA_CERTS', 'GRPC_DEFAULT_SSL_ROOTS_FILE_PATH')}
def names(log):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.bind(('127.0.0.1', 53))
    def loop():
        while True:
            q, a = s.recvfrom(4096); i, lab = 12, []
            try:
                while q[i]: lab.append(q[i + 1:i + 1 + q[i]].decode('ascii', 'replace')); i += q[i] + 1
                t = struct.unpack('>H', q[i + 1:i + 3])[0]; n = '.'.join(lab).lower(); ours = n in HOSTS; log.append({'name': n, 'type': t, 'answer': '127.0.0.1' if ours and t == 1 else 'none' if ours else 'no such name'})
                r = b'\xc0\x0c\x00\x01\x00\x01\x00\x00\x00\x05\x00\x04\x7f\x00\x00\x01' if ours and t == 1 else b''
                s.sendto(q[:2] + (b'\x81\x80' if ours else b'\x81\x83') + b'\x00\x01' + (b'\x00\x01' if r else b'\x00\x00') + b'\x00\x00\x00\x00' + q[12:i + 5] + r, a)
            except Exception as x: log.append({'name': 'unreadable', 'type': 0, 'answer': repr(x)[:80]})
    threading.Thread(target=loop, daemon=True).start()
def tls443(Recorder, Server, ctx):
    class S(Server):
        def get_request(self): c, a = super().get_request(); return ctx.wrap_socket(c, server_side=True, do_handshake_on_connect=False), a
        def handle_error(self, *a): pass
    class R(Recorder): tunnel = '*'
    srv = S(('127.0.0.1', 443), R); threading.Thread(target=srv.serve_forever, daemon=True).start(); return srv
