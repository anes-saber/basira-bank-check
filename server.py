#!/usr/bin/env python3
"""Standalone web app for the bank account check: static files + a small JSON API.

Only the standard library plus the numpy/pandas the classifier already needs.
Uploaded CSVs are read in memory and never written to disk.

    python3 server.py [port]        ->  http://127.0.0.1:8420
"""
import io
import json
import re
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pandas as pd

from engine import classify

HERE = Path(__file__).resolve().parent
STATIC = HERE / "static"
ENGINE = HERE / "engine"
MAX_BYTES = 5_000_000
ORDER = ["VERIFY NOW", "WATCH", "SAFE"]
DEMO_NAME = re.compile(r"/api/demo/([A-Za-z0-9_-]+)\.csv")


def accounts():
    rows = json.loads((ENGINE / "statuses.json").read_text())
    return sorted(rows, key=lambda r: (ORDER.index(r["status"]), r["account"]))


DEMOS = {r["account"] for r in accounts()}


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(STATIC), **kwargs)

    def reply(self, payload, status=200, ctype="application/json", raw=None):
        body = raw if raw is not None else json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path.rstrip("/") == "/api/accounts":
            return self.reply({"accounts": accounts()})
        match = DEMO_NAME.fullmatch(path)
        if match:
            name = match.group(1)
            if name not in DEMOS:
                return self.reply({"error": "Unknown demo file."}, 404)
            return self.reply(None, raw=(ENGINE / "demo" / f"{name}.csv").read_bytes(), ctype="text/csv")
        if path.startswith("/api/"):
            return self.reply({"error": "Unknown endpoint."}, 404)
        return super().do_GET()

    def do_POST(self):
        if self.path.split("?")[0].rstrip("/") != "/api/check":
            return self.reply({"error": "Unknown endpoint."}, 404)
        size = int(self.headers.get("Content-Length") or 0)
        if not 0 < size <= MAX_BYTES:
            return self.reply({"error": "Choose a CSV file under 5 MB."}, 400)
        body = self.rfile.read(size)
        try:
            table = pd.read_csv(io.StringIO(body.decode("utf-8-sig")))
            return self.reply({"status": classify(table)})
        except Exception as exc:
            return self.reply({"error": f"This file cannot be read: {exc}"}, 400)

    def end_headers(self):
        if not self.path.startswith("/api/"):
            self.send_header("Cache-Control", "no-cache")
        super().end_headers()


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8420
    print(f"Bank account check -> http://127.0.0.1:{port}  (Ctrl+C to stop)")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
