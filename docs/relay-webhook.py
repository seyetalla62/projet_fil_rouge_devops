#!/usr/bin/env python3
import http.server
import urllib.request
import urllib.error

JENKINS = "http://127.0.0.1:8080/github-webhook/"

class Relay(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        size = int(self.headers.get("content-length", 0))
        body = self.rfile.read(size)
        req = urllib.request.Request(JENKINS, data=body, method="POST")
        for name in ("content-type", "x-github-event", "x-github-delivery"):
            if self.headers.get(name):
                req.add_header(name, self.headers[name])
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                code = resp.status
        except urllib.error.HTTPError as err:
            code = err.code
        self.send_response(code)
        self.end_headers()
        print("Événement", self.headers.get("x-github-event"), "relayé à Jenkins ->", code, flush=True)

    def log_message(self, *args):
        pass

http.server.HTTPServer(("127.0.0.1", 9000), Relay).serve_forever()
