"""Minimal Streamable-HTTP MCP client for the local dcc-mcp-speedtree service.

Use when the current agent session has not loaded the SpeedTree MCP tools
(e.g. Antigravity was not refreshed after the service started). Standard
library only; bypasses system HTTP proxies for the loopback service.

Examples (PowerShell):
  python speedtree_mcp.py list
  python speedtree_mcp.py call inspect_graph --load speedtree-nodes --args-file a.json
  python speedtree_mcp.py call discover_templates --load speedtree-nodes `
      --arg speedtree_root="C:/Program Files/SpeedTree/SpeedTree Cinema v9.3.0"

Each invocation opens a fresh MCP session, so pass every Skill a tool needs
with --load (repeatable) in the same command.
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request

DEFAULT_URL = "http://127.0.0.1:18765/mcp"


class Client:
    def __init__(self, url: str, timeout: float):
        self.url = url
        self.timeout = timeout
        self.sid = None
        self.next_id = 1
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def _post(self, payload):
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        }
        if self.sid:
            headers["Mcp-Session-Id"] = self.sid
        req = urllib.request.Request(
            self.url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST"
        )
        with self.opener.open(req, timeout=self.timeout) as resp:
            self.sid = resp.headers.get("Mcp-Session-Id") or self.sid
            body = resp.read().decode("utf-8", "replace")
        if not body.strip():
            return None
        if body.lstrip().startswith("{"):
            return json.loads(body)
        last = None
        for line in body.splitlines():
            if line.startswith("data:"):
                msg = json.loads(line[5:])
                if msg.get("id") == payload.get("id"):
                    return msg
                last = msg
        return last

    def request(self, method, params=None):
        payload = {"jsonrpc": "2.0", "id": self.next_id, "method": method}
        self.next_id += 1
        if params is not None:
            payload["params"] = params
        msg = self._post(payload)
        if msg and "error" in msg:
            raise RuntimeError(json.dumps(msg["error"], ensure_ascii=False))
        return (msg or {}).get("result")

    def initialize(self):
        self.request(
            "initialize",
            {
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "clientInfo": {"name": "speedtree-mcp-cli", "version": "1"},
            },
        )
        self._post({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def call(self, name, arguments):
        return self.request("tools/call", {"name": name, "arguments": arguments})


def parse_args(argv):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("--url", default=DEFAULT_URL)
    p.add_argument("--timeout", type=float, default=900)
    sub = p.add_subparsers(dest="cmd", required=True)
    ls = sub.add_parser("list", help="list currently exposed tools")
    ls.add_argument("--load", action="append", default=[], help="Skill to load first")
    c = sub.add_parser("call", help="call one tool")
    c.add_argument("tool")
    c.add_argument("--load", action="append", default=[], help="Skill to load first")
    c.add_argument("--args-file", help="UTF-8 JSON file with the tool arguments")
    c.add_argument("--args", help="inline JSON arguments")
    c.add_argument("--arg", action="append", default=[], help="key=value (value parsed as JSON if possible)")
    c.add_argument("--out", help="also write the full JSON result to this file")
    return p.parse_args(argv)


def build_arguments(a):
    args = {}
    if a.args_file:
        with open(a.args_file, encoding="utf-8-sig") as f:
            args.update(json.load(f))
    if a.args:
        args.update(json.loads(a.args))
    for item in a.arg:
        key, _, raw = item.partition("=")
        try:
            args[key] = json.loads(raw)
        except json.JSONDecodeError:
            args[key] = raw
    return args


def main(argv=None):
    a = parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    client = Client(a.url, a.timeout)
    try:
        client.initialize()
        for skill in a.load:
            client.call("load_skill", {"skill_name": skill})
        if a.cmd == "list":
            tools = client.request("tools/list")["tools"]
            for t in tools:
                print(f"{t['name']}: {(t.get('description') or '').splitlines()[0][:110]}")
            return 0
        result = client.call(a.tool, build_arguments(a))
    except urllib.error.URLError as exc:
        print(f"Cannot reach {a.url}: {exc}. Start the service first.", file=sys.stderr)
        return 2
    shown = (result or {}).get("structuredContent", result)
    text = json.dumps(shown, ensure_ascii=False, indent=2)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(text)
    print(text)
    return 1 if (result or {}).get("isError") else 0


if __name__ == "__main__":
    raise SystemExit(main())
