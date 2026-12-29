"""index_only.py   the only way out of an install box. The box has an own network namespace with nothing but loopback; this program is its one door.
Outside:  index_only.py out SOCKET LOG CMD...   listens on a unix socket (which `box` binds into the sandbox), starts CMD (bwrap) and ends with it.
          It opens a connection only for `CONNECT HOST:443` with HOST in INDEX. It looks the name up itself, and refuses the request if any address of the name is
          not a public IPv4 address (private, loopback, link-local, Tailscale's 100.64.0.0/10, multicast, reserved). It connects to the address it has checked.
          Every request goes to LOG: allowed or refused, and why.
Inside:   index_only.py in SOCKET CMD...        a plain relay from 127.0.0.1:3128 to the socket, because installers speak to a proxy by address. Then CMD.
Limit: the tunnel is encrypted, so what is asked inside it from the index's own servers is not seen here."""
import ctypes, ipaddress, os, signal, socket, subprocess, sys, threading, time
INDEX = ('pypi.org', 'files.pythonhosted.org'); PORT = 3128
def public(a):
    i = ipaddress.ip_address(a); return i.version == 4 and i.is_global and not (i.is_multicast or i.is_reserved or i.is_private or i.is_loopback or i.is_link_local or i in ipaddress.ip_network('100.64.0.0/10'))
def decide(line, lookup=lambda h: sorted({x[4][0] for x in socket.getaddrinfo(h, 443, socket.AF_INET, socket.SOCK_STREAM)})):
    """(address, '') or (None, reason) for the first line of a request."""
    w = line.split()
    if len(w) != 3 or w[0] != 'CONNECT': return None, 'not a CONNECT'
    h, _, p = w[1].rpartition(':')
    if h not in INDEX or p != '443': return None, 'host not on the list'
    try: a = lookup(h)
    except OSError: return None, 'NO ANSWER from the name service'
    if not a or not all(public(x) for x in a): return None, f'address not public: {a}'
    return a, ''
def pump(a, b):
    try:
        while (d := a.recv(262144)): b.sendall(d)
    except OSError: pass
    try: b.shutdown(socket.SHUT_WR)
    except OSError: pass
def join(a, b):
    t = threading.Thread(target=pump, args=(a, b), daemon=True); t.start(); pump(b, a); t.join(); a.close(); b.close()
def serve(s, handle):
    def loop():
        while True:
            c, _ = s.accept(); threading.Thread(target=handle, args=(c,), daemon=True).start()
    s.listen(256); threading.Thread(target=loop, daemon=True).start()
def outside(sock, log, cmd):
    L = open(log, 'a', buffering=1); lock = threading.Lock()
    def note(*x):
        with lock: L.write('\t'.join((time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), *x)) + '\n')
    def one(c):
        c.settimeout(30); h = b''
        try:
            while b'\r\n\r\n' not in h and len(h) < 16384:
                d = c.recv(1)     # byte by byte: nothing behind the head is taken away from the tunnel
                if not d: return c.close()
                h += d
            line = h.split(b'\r\n')[0].decode('latin-1')[:300]; a, why = decide(line)
            if a:
                try: o = socket.create_connection((a[0], 443), 20)
                except OSError as x: a, why = None, f'NO ANSWER from the index: {x}'
            if not a: note('refused', repr(line), why); c.sendall(b'HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\nConnection: close\r\n\r\n'); return c.close()
            note('allowed', repr(line), a[0]); c.settimeout(None); o.settimeout(None); c.sendall(b'HTTP/1.1 200 Connection established\r\n\r\n'); join(c, o)
        except OSError: c.close()
    if os.path.exists(sock): os.remove(sock)
    s = socket.socket(socket.AF_UNIX); s.bind(sock); serve(s, one)
    try: return subprocess.call(cmd)
    finally: os.remove(sock); os.rmdir(os.path.dirname(sock))
def inside(sock, cmd):
    def one(c):
        try: o = socket.socket(socket.AF_UNIX); o.connect(sock)
        except OSError: return c.close()
        join(c, o)
    s = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); s.bind(('127.0.0.1', PORT)); serve(s, one)
    u = f'http://127.0.0.1:{PORT}'; e = dict(os.environ, **{k: u for k in ('HTTP_PROXY', 'HTTPS_PROXY', 'ALL_PROXY', 'http_proxy', 'https_proxy', 'all_proxy')})
    return subprocess.call(cmd, env=e)
if __name__ == '__main__':
    ctypes.CDLL(None).prctl(1, signal.SIGKILL)     # ends with its parent
    r = outside(sys.argv[2], sys.argv[3], sys.argv[4:]) if sys.argv[1] == 'out' else inside(sys.argv[2], sys.argv[3:])
    sys.stdout.flush(); os._exit(r if r >= 0 else 128 - r)
