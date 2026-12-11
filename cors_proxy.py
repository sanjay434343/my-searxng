import http.server
import urllib.request
import urllib.error


class CorsProxyHandler(http.server.BaseHTTPRequestHandler):
    def do_OPTIONS(self):
        self.send_response(204)
        self._send_cors_headers()
        self.end_headers()

    def do_GET(self):
        target = f"http://127.0.0.1:8081{self.path}"
        req = urllib.request.Request(target, method="GET")
        for key in ("Accept", "User-Agent", "Accept-Language"):
            if key in self.headers:
                req.add_header(key, self.headers[key])
        req.add_header("X-Forwarded-For", self.client_address[0])
        req.add_header("X-Real-IP", self.client_address[0])

        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                body = resp.read()
                self.send_response(resp.status)
                for k, v in resp.getheaders():
                    if k.lower() not in ("transfer-encoding", "connection", "access-control-allow-origin"):
                        self.send_header(k, v)
                self._send_cors_headers()
                self.end_headers()
                self.wfile.write(body)
        except urllib.error.HTTPError as e:
            body = e.read()
            self.send_response(e.code)
            self._send_cors_headers()
            self.end_headers()
            self.wfile.write(body)
        except Exception as e:
            self.send_response(502)
            self._send_cors_headers()
            self.end_headers()
            self.wfile.write(str(e).encode("utf-8"))

    def _send_cors_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "*")


if __name__ == "__main__":
    server = http.server.ThreadingHTTPServer(("0.0.0.0", 8080), CorsProxyHandler)
    server.serve_forever()
