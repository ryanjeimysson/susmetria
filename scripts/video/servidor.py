"""Serve web/dist localmente e repassa /api/ ao dashboard publicado (para capturas do vídeo)."""
import http.server, pathlib, urllib.request

SITE = "http://kyrlxzknkfakyod9hs9avrv4.187.41.111.146.sslip.io"
DIST = pathlib.Path(__file__).resolve().parents[2] / "web/dist"


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(DIST), **k)

    def do_GET(self):
        if self.path.startswith("/api/"):
            with urllib.request.urlopen(SITE + self.path, timeout=30) as r:
                corpo, tipo = r.read(), r.headers.get("Content-Type", "application/json")
            self.send_response(200)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(corpo)))
            self.end_headers()
            self.wfile.write(corpo)
        else:
            super().do_GET()

    def log_message(self, *a):
        pass


http.server.ThreadingHTTPServer(("127.0.0.1", 8765), H).serve_forever()
