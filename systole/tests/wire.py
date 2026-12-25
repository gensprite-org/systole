"""How the tests talk to a session like its window does. Python doesn't know these sockets on Windows, but Windows does."""
import os, socket, sys, tempfile

WINDOWS = sys.platform == "win32"

def program(root): return os.path.join(root, "bin", "systole.exe" if WINDOWS else "systole")

class WindowsSocket:
    def __init__(self, path):
        import ctypes
        self.c = ctypes; self.ws = ws = ctypes.WinDLL("ws2_32")
        ws.socket.restype = ctypes.c_size_t
        for f in (ws.connect, ws.send, ws.recv, ws.closesocket): f.argtypes = [ctypes.c_size_t, ctypes.c_char_p, ctypes.c_int, ctypes.c_int][: {"connect": 3, "closesocket": 1}.get(f.__name__, 4)]
        self.s = ws.socket(1, 1, 0)
        address = b"\1\0" + path.encode().ljust(108, b"\0")
        if ws.connect(self.s, address, len(address)): raise ConnectionRefusedError(path)
    def sendall(self, data):
        while data:
            n = self.ws.send(self.s, data, len(data), 0)
            if n <= 0: raise ConnectionError("the session is gone")
            data = data[n:]
    def recv(self, most):
        into = self.c.create_string_buffer(most)
        n = self.ws.recv(self.s, into, most, 0)
        if n <= 0: raise ConnectionError("the session hung up")
        return into.raw[:n]
    def close(self): self.ws.closesocket(self.s)

def connect(tmp, name):
    """A connection to the session, whose TMPDIR is `tmp`."""
    if WINDOWS: socket.socket().close(); return WindowsSocket(os.path.join(tmp, "systole-sessions", name + ".sock"))
    c = socket.socket(socket.AF_UNIX); c.connect(os.path.join(tmp, f"systole-{os.getuid()}", name + ".sock"))
    return c

def last_error():
    import ctypes
    return ctypes.WinDLL("ws2_32").WSAGetLastError() if WINDOWS else ""
