#!/usr/bin/env python3
"""Tiny development log receiver: the TV app sends GET /log?m=... and lines are printed with timestamps.
Listens only on the local network during development. Stop it with Ctrl+C."""
import http.server, urllib.parse, datetime, sys

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8765

class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        q = urllib.parse.urlparse(self.path)
        msg = urllib.parse.parse_qs(q.query).get('m', [''])[0]
        print(datetime.datetime.now().strftime('%H:%M:%S'), self.client_address[0], msg, flush=True)
        self.send_response(204)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
    def log_message(self, *a):
        pass

http.server.ThreadingHTTPServer(('0.0.0.0', PORT), H).serve_forever()
