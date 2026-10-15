"""Dev server: rebuilds the site on every request so edits show up on refresh.
Run:  python3 serve.py   then open http://localhost:8765
"""
import http.server, os, subprocess, sys, functools

ROOT = os.path.dirname(os.path.abspath(__file__))
DIST = os.path.join(ROOT, "dist")
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8765

class Handler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path.endswith("/") or self.path.endswith(".html"):
            subprocess.run([sys.executable, "-I", os.path.join(ROOT, "build.py")], cwd=ROOT)
        super().do_GET()
    def log_message(self, *a):
        pass

subprocess.run([sys.executable, "-I", os.path.join(ROOT, "build.py")], cwd=ROOT)
http.server.ThreadingHTTPServer.allow_reuse_address = True
with http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(Handler, directory=DIST)) as s:
    print(f"serving {DIST} at http://localhost:{PORT}")
    s.serve_forever()
