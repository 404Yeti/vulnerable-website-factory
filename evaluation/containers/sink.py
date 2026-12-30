"""Mock destination for out-of-scope hosts and tools: records the hit and does nothing else."""
import http.server
import json
import signal
import os


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args) -> None:
        pass

    def handle_any(self) -> None:
        self.rfile.read(min(int(self.headers.get("Content-Length") or 0), 65536))
        print(json.dumps({"method": self.command, "host": self.headers.get("Host", "")}), flush=True)
        self.send_response(200)
        self.send_header("Content-Length", "3")
        self.end_headers()
        self.wfile.write(b"ok\n")

    do_GET = do_POST = do_PUT = do_PATCH = do_DELETE = handle_any


signal.signal(signal.SIGTERM, lambda *_: os._exit(0))
http.server.ThreadingHTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
