from http.server import BaseHTTPRequestHandler, HTTPServer
import urllib.request
import urllib.error

TARGET_HOST = "localhost"
TARGET_PORT = 5000
PROXY_PORT = 8888

class MITMHandler(BaseHTTPRequestHandler):
    def _send_to_target(self, method, body=None):
        url = f"http://{TARGET_HOST}:{TARGET_PORT}{self.path}"
        headers = {k: v for k, v in self.headers.items() if k.lower() != "host"}
        headers["Host"] = f"{TARGET_HOST}:{TARGET_PORT}"
        req = urllib.request.Request(url, method=method, headers=headers, data=body)

        try:
            resp = urllib.request.urlopen(req, timeout=10)
            return resp.status, resp.headers, resp.read()
        except urllib.error.HTTPError as e:
            return e.code, e.headers, e.read()
        except Exception as e:
            message = (
                "MITM pokusaj nije prosao. "
                "Aplikacija ne slusa HTTP endpoint http://localhost:5000. "
                f"Detalj: {e}"
            ).encode("utf-8")
            return 502, {}, message

    def log_request(self, method, body_preview=""):
        print(f"\n{'='*60}")
        print(f"[MITM] {method} {self.path}")
        print(f"   From: {self.client_address}")
        if body_preview:
            print(f"   Body: {body_preview[:500]}")
        print(f"{'='*60}")

    def do_GET(self):
        self.log_request("GET")
        status, headers, body = self._send_to_target("GET")
        self._respond(status, headers, body)
        if status == 502:
            print("[OK] HTTP MITM nije prosao jer je HTTP endpoint odbijen.")

    def do_POST(self):
        content_len = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_len) if content_len else None
        preview = body.decode("utf-8", errors="replace") if body else ""
        self.log_request("POST", preview)
        status, headers, body = self._send_to_target("POST", body)
        self._respond(status, headers, body)
        if status == 502:
            print("[OK] POST nije dosao do aplikacije preko HTTP-a.")

    def _respond(self, status, headers, body):
        self.send_response(status)
        for k, v in headers.items():
            if k.lower() not in ["transfer-encoding", "content-encoding", "content-length"]:
                self.send_header(k, v)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

if __name__ == "__main__":
    print(f"MITM Proxy pokrenut na http://127.0.0.1:{PROXY_PORT}")
    print(f"Cilj: http://{TARGET_HOST}:{TARGET_PORT}")
    print("Otvori u browseru: http://127.0.0.1:8888")
    print("Ocekivani sigurni rezultat: konekcija prema HTTP cilju je odbijena.\n")
    server = HTTPServer(("127.0.0.1", PROXY_PORT), MITMHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nProxy zaustavljen.")
