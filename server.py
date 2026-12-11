import http.server
import urllib.request
import urllib.error
import os

PORT = 3000
OLLAMA_BASE = "http://127.0.0.1:11434"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))


class AppHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/api/"):
            self._proxy_ollama("GET")
            return

        file_path = os.path.join(BASE_DIR, "search.html")
        with open(file_path, "rb") as f:
            content = f.read()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_POST(self):
        if self.path.startswith("/api/"):
            self._proxy_ollama("POST")
            return
        self.send_response(404)
        self.end_headers()

    def _proxy_ollama(self, method):
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length) if length > 0 else None
        req = urllib.request.Request(
            f"{OLLAMA_BASE}{self.path}",
            data=body,
            method=method,
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=600) as resp:
                self.send_response(resp.status)
                self.send_header("Content-Type", resp.headers.get("Content-Type", "application/json"))
                self.end_headers()
                while True:
                    chunk = resp.read(1024)
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    self.wfile.flush()
        except urllib.error.HTTPError as e:
            err_body = e.read()
            self.send_response(e.code)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(err_body)
        except Exception as e:
            self.send_response(502)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(str(e).encode("utf-8"))


if __name__ == "__main__":
    print(f"Serving AI Search at http://localhost:{PORT}")
    http.server.ThreadingHTTPServer(("127.0.0.1", PORT), AppHandler).serve_forever()
