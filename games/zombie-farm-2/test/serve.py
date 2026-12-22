"""serve.py DIST SAVEDIR [PORT]: serve the built game with a stand-in for the Android bridge.

The stand-in keeps the save in SAVEDIR as the app does, so a fresh browser profile
shows whether a lost localStorage is restored. Run with python3 -I.
"""

import http.server
import pathlib
import sys

dist, saves = sys.argv[1], pathlib.Path(sys.argv[2])
STUB = b"""(function () {
  function call(method, url, body) { var x = new XMLHttpRequest(); x.open(method, url, false); x.send(body); return x.responseText; }
  window.Worker = undefined; // the app must not need one: a worker's requests may miss its file handler
  window.ZFNative = {
    readSave: function (previous) { return call("GET", "/__save/" + (previous ? "previous" : "current")); },
    writeSave: function (text, keep) { return call("POST", "/__save/" + (keep ? "keep" : "replace"), text) === "ok"; },
    exportSave: function (raw, name) { window.__exported = { name: name, size: raw.length }; }
  };
})();"""


class Handler(http.server.SimpleHTTPRequestHandler):
	def __init__(self, *a):
		super().__init__(*a, directory=dist)

	def reply(self, body, kind="text/plain"):
		self.send_response(200)
		self.send_header("Content-Type", kind)
		self.send_header("Content-Length", str(len(body)))
		self.end_headers()
		self.wfile.write(body)

	def do_GET(self):
		if self.path == "/__stub.js":
			return self.reply(STUB, "text/javascript")
		if self.path.startswith("/__save/"):
			file = saves / ("farm.json" if self.path.endswith("current") else "farm.previous.json")
			return self.reply(file.read_bytes() if file.exists() else b"")
		if self.path in ("/", "/index.html"):
			page = pathlib.Path(dist, "index.html").read_bytes()
			return self.reply(
				page.replace(
					b'<script src="./native.js">', b'<script src="/__stub.js"></script><script src="./native.js">'
				),
				"text/html",
			)
		super().do_GET()

	def do_POST(self):
		body = self.rfile.read(int(self.headers["Content-Length"]))
		file = saves / "farm.json"
		if self.path.endswith("keep") and file.exists():
			file.rename(saves / "farm.previous.json")
		file.write_bytes(body)
		self.reply(b"ok")

	def log_message(self, fmt, *args):
		if args[1:] and str(args[1]).startswith(("4", "5")):
			super().log_message(fmt, *args)


http.server.ThreadingHTTPServer(("127.0.0.1", int(sys.argv[3]) if len(sys.argv) > 3 else 8722), Handler).serve_forever()
