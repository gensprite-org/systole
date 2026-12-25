"""What Windows does with a connection that nobody has accepted when the listener goes away. Only for looking into this."""
import ctypes as c, os, socket, struct, subprocess, sys, tempfile, threading, time
ws = c.WinDLL("ws2_32"); ws.socket.restype = c.c_size_t; ws.accept.restype = c.c_size_t
N = c.c_size_t
for f, a in ((ws.bind, [N, c.c_char_p, c.c_int]), (ws.connect, [N, c.c_char_p, c.c_int]), (ws.listen, [N, c.c_int]), (ws.send, [N, c.c_char_p, c.c_int, c.c_int]), (ws.recv, [N, c.c_char_p, c.c_int, c.c_int]), (ws.closesocket, [N]), (ws.accept, [N, c.c_void_p, c.c_void_p]), (ws.setsockopt, [N, c.c_int, c.c_int, c.c_char_p, c.c_int]), (ws.WSAPoll, [c.c_char_p, c.c_ulong, c.c_int])): f.argtypes = a
socket.socket().close()
def address(p): return b"\1\0" + p.encode().ljust(108, b"\0")
def listener(p): s = ws.socket(1, 1, 0); a = address(p); print("bind", ws.bind(s, a, 110), "listen", ws.listen(s, 128), flush=True); return s
def client(p): s = ws.socket(1, 1, 0); a = address(p); r = ws.connect(s, a, 110); print("  connect", r, "send", ws.send(s, b"hi\n", 3, 0)); return s
if len(sys.argv) > 1: listener(sys.argv[1]); time.sleep(60); sys.exit()
def wait(s, what, options=None):
    got = []
    def go():
        t = time.time(); b = c.create_string_buffer(100); n = ws.recv(s, b, 100, 0); got.append((n, ws.WSAGetLastError(), round(time.time() - t, 2)))
    t = threading.Thread(target=go, daemon=True); t.start(); t.join(6)
    print(what, "->", got[0] if got else "STILL WAITING after 6 s", flush=True)
d = tempfile.mkdtemp()
p = os.path.join(d, "a"); l = listener(p); s = client(p); threading.Timer(1, lambda: ws.closesocket(l)).start(); wait(s, "listener closed while a client waits")
p = os.path.join(d, "b"); l = listener(p); s = client(p); threading.Timer(1, lambda: (os.remove(p), ws.closesocket(l))).start(); wait(s, "file removed, listener closed")
p = os.path.join(d, "c"); k = subprocess.Popen([sys.executable, __file__, p]); time.sleep(2); s = client(p); threading.Timer(1, k.kill).start(); wait(s, "program with the listener killed")
p = os.path.join(d, "d"); l = listener(p); s = client(p); q = ws.accept(l, None, None); threading.Timer(1, lambda: ws.closesocket(q)).start(); wait(s, "accepted, then closed without an answer")
p = os.path.join(d, "e"); l = listener(p); s = client(p); print("SO_RCVTIMEO", ws.setsockopt(s, 0xFFFF, 0x1006, struct.pack("<I", 1500), 4)); wait(s, "time limit on receiving")
p = os.path.join(d, "f"); l = listener(p); s = client(p)
def poll(ms): b = c.create_string_buffer(struct.pack("<QhhI", s, 0x0100, 0, 0), 16); t = time.time(); r = ws.WSAPoll(b, 1, ms); return r, hex(struct.unpack("<QhhI", b.raw)[2]), round(time.time() - t, 2)
print("WSAPoll while nothing comes", poll(700)); q = ws.accept(l, None, None); ws.send(q, b"yes\n", 4, 0); print("WSAPoll with an answer", poll(700)); ws.closesocket(l); s2 = s
p = os.path.join(d, "g"); l = listener(p); s = client(p); ws.closesocket(l); print("WSAPoll after the listener closed", poll(1500))
os._exit(0)
