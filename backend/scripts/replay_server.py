"""Serves recorded provider responses for offline development and browser tests.

    python scripts/replay_server.py tests/fixtures/providers 9100

Files are named after the request, with "/" replaced by "__":
    api.lever.co__v0__postings__example.json

Point the API at it with PROVIDER_REPLAY_URL=http://127.0.0.1:9100. Listings loaded this way are labelled as
demonstration data, and the setting is rejected in production.
"""

import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


def serve(folder: Path, port: int) -> None:
    files = {p.name: p for p in folder.glob("*.json")}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            name = self.path.split("?")[0].strip("/").replace("/", "__") + ".json"
            body = files[name].read_bytes() if name in files else b'{"error": "not recorded"}'
            self.send_response(200 if name in files else 404)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_args) -> None:
            pass

    print(f"Serving {len(files)} recorded responses on port {port}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()


if __name__ == "__main__":
    serve(Path(sys.argv[1]), int(sys.argv[2]))
