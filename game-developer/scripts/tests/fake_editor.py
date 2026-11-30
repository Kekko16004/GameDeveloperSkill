"""A fake Nucleon editor MCP server for the ncli tests (standard library only): HTTP on an ephemeral port, the JSON-RPC methods ncli uses
(initialize, tools/list with paging, tools/call) and a small tool table. Nothing here starts an engine.

    srv = FakeEditor(tools=..., handlers=...)       srv.start(); srv.port; ...; srv.stop()
    srv.calls                                       [(tool, args)] in the order they arrived
    srv.list_calls                                  how many tools/list requests were answered
"""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

TOOLS = [
    {"name": "editor_state", "title": "Editor state", "description": "Project folder, open level and whether it has unsaved changes, Play state.",
     "inputSchema": {"type": "object", "properties": {}}, "_meta": {"nucleon/category": "core", "nucleon/timeoutSeconds": 120}},
    {"name": "perf_sample", "title": "Frame rate", "description": "The frame rate a player gets over N seconds. start_play runs Play first.",
     "inputSchema": {"type": "object", "properties": {
         "seconds": {"type": "number", "description": "How long to measure (1 to 120)", "minimum": 1, "maximum": 120},
         "start_play": {"type": "boolean", "description": "Start Play first"}}},
     "_meta": {"nucleon/category": "play", "nucleon/timeoutSeconds": 120}},
    {"name": "entity_modify", "title": "Modify", "description": "Changes name, position, rotation, scale of an entity.",
     "inputSchema": {"type": "object", "properties": {
         "id": {"type": "integer", "description": "Entity id"}, "name": {"type": "string", "description": "Entity name"},
         "position": {"type": "array", "items": {"type": "number"}, "minItems": 3, "maxItems": 3, "description": "x, y, z meters (Z up)"},
         "mode": {"type": "string", "enum": ["set", "add"], "description": "How"}}, "required": ["id"]},
     "_meta": {"nucleon/category": "entity", "nucleon/timeoutSeconds": 120}},
    {"name": "profile_read", "title": "Read capture", "description": "What a .ncprof capture says, as data: summary, frames, worst.",
     "inputSchema": {"type": "object", "properties": {"action": {"type": "string", "enum": ["list", "summary", "frames", "worst"], "description": "What"},
                                                      "path": {"type": "string", "description": "The capture"}}},
     "_meta": {"nucleon/category": "core", "nucleon/timeoutSeconds": 120}},
]


class FakeEditor:
    def __init__(self, tools=None, handlers=None, token=None, page=0):
        self.tools = list(tools if tools is not None else TOOLS)
        self.handlers = handlers or {}
        self.token = token
        self.page = page          # >0: tools/list answers this many tools per page with nextCursor
        self.calls, self.list_calls = [], 0
        self.lock = threading.Lock()
        self.httpd = None

    # --- the JSON-RPC side
    def rpc(self, msg):
        method, params, mid = msg.get("method"), msg.get("params") or {}, msg.get("id")
        if method == "initialize":
            return {"jsonrpc": "2.0", "id": mid, "result": {"protocolVersion": "2025-06-18", "capabilities": {"tools": {}},
                                                            "serverInfo": {"name": "nucleon-editor", "version": "0.1"}}}
        if method == "tools/list":
            with self.lock:
                self.list_calls += 1
            start = int(params.get("cursor") or 0)
            tools = self.tools[start:start + self.page] if self.page else self.tools
            res = {"tools": tools}
            if self.page and start + self.page < len(self.tools):
                res["nextCursor"] = str(start + self.page)
            return {"jsonrpc": "2.0", "id": mid, "result": res}
        if method == "tools/call":
            name, args = params.get("name"), params.get("arguments") or {}
            with self.lock:
                self.calls.append((name, args))
            if name not in {t["name"] for t in self.tools} and name not in self.handlers:
                return {"jsonrpc": "2.0", "id": mid, "result": {"isError": True, "content": [{"type": "text", "text": "error [not_found]: unknown tool " + str(name)}]}}
            h = self.handlers.get(name)
            data = h(args) if callable(h) else (h if h is not None else {"ok": True, "tool": name, "args": args})
            if isinstance(data, Exception):
                return {"jsonrpc": "2.0", "id": mid, "result": {"isError": True, "content": [{"type": "text", "text": str(data)}]}}
            return {"jsonrpc": "2.0", "id": mid, "result": {"content": [{"type": "text", "text": json.dumps(data)}], "structuredContent": data}}
        if method == "ping":
            return {"jsonrpc": "2.0", "id": mid, "result": {}}
        return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": "method not found: %s" % method}}

    def start(self):
        outer = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"ok")

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"null")
                if outer.token and self.headers.get("Authorization") != "Bearer " + outer.token:
                    self.send_response(401)
                    self.end_headers()
                    return
                out = [outer.rpc(m) for m in body] if isinstance(body, list) else outer.rpc(body)
                data = json.dumps(out).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

        self.httpd = HTTPServer(("127.0.0.1", 0), H)
        self.port = self.httpd.server_address[1]
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        return self

    def stop(self):
        if self.httpd:
            self.httpd.shutdown()
            self.httpd.server_close()
