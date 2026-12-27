"""One-page loopback origin for the handbook. No file or directory serving."""
from http.server import BaseHTTPRequestHandler, HTTPServer


class Page(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def respond(self, status, body):
        self.send_response_only(status)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Connection", "close")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def do_GET(self):
        self.respond(200, b"Hello from MOGRA\n")

    def send_error(self, code, message=None, explain=None):
        self.respond(code, b"Request rejected\n")


if __name__ == "__main__":
    with HTTPServer(("127.0.0.1", 8080), Page) as server:
        server.serve_forever()
