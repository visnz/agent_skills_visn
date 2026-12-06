#!/usr/bin/env python3
"""调用本机 C4D MCP（HTTP + JSON-RPC），只依赖 Python 标准库。

端口与 token 属于现场参数，默认从客户端的 mcp.json 读取，也可用参数覆盖：

    python c4d_call.py ping
    python c4d_call.py tools
    python c4d_call.py --timeout 120 py 建模.py
    python c4d_call.py tool render_preview_image --args-file args.json

默认读取 ~/.workbuddy/mcp.json 的 mcpServers.c4d；切换到其他 URL 时按需显式指定 --token。
数组、对象参数建议写进 UTF-8 JSON 文件用 --args-file，避免 shell 吃掉引号。
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request

DEFAULT_CONFIG = os.path.join(os.path.expanduser("~"), ".workbuddy", "mcp.json")


def load_config(path: str, name: str) -> dict:
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        return {}
    except json.JSONDecodeError as exc:
        print("配置不是合法 JSON：%s" % exc, file=sys.stderr)
        return {}
    servers = data.get("mcpServers") or data.get("mcp_servers") or {}
    entry = servers.get(name) or {}
    headers = entry.get("headers") or {}
    auth = headers.get("Authorization") or headers.get("authorization") or ""
    token = auth.split("Bearer", 1)[1].strip() if "Bearer" in auth else entry.get("token", "")
    return {"url": entry.get("url", ""), "token": token}


class Client:
    def __init__(self, url: str, token: str, timeout: float = 180.0):
        self.url = url
        self.token = token
        self.timeout = timeout
        self._id = 0

    def rpc(self, method: str, params: dict | None = None):
        self._id += 1
        body = json.dumps({
            "jsonrpc": "2.0", "id": self._id, "method": method,
            "params": params or {},
        }).encode("utf-8")
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        }
        req = urllib.request.Request(self.url, data=body, method="POST", headers=headers)
        if self.token:
            req.add_unredirected_header("Authorization", "Bearer " + self.token)
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            raw = resp.read().decode("utf-8", "replace")
        # 响应可能是 SSE，逐行找 data:
        for line in raw.splitlines():
            if line.startswith("data: "):
                return json.loads(line[6:])
        return json.loads(raw) if raw.strip() else {}

    def call(self, name: str, args: dict, timeout: float | None = None):
        if timeout:
            self.timeout = timeout
        data = self.rpc("tools/call", {"name": name, "arguments": args})
        if "error" in data:
            return {"isError": True, "error": data["error"]}
        result = data.get("result") or {}
        out = {"isError": bool(result.get("isError"))}
        texts = [c.get("text", "") for c in result.get("content", []) if c.get("type") == "text"]
        if texts:
            out["text"] = texts
        other = [c.get("type") for c in result.get("content", []) if c.get("type") != "text"]
        if other:
            out["other"] = other
        if "structuredContent" in result:
            out["structured"] = result["structuredContent"]
        return out


def main() -> int:
    ap = argparse.ArgumentParser(description="C4D MCP 调用")
    ap.add_argument("--config", default=DEFAULT_CONFIG, help="客户端 mcp.json 路径")
    ap.add_argument("--server", default="c4d", help="mcp.json 中的服务器名，默认 c4d")
    ap.add_argument("--url", help="覆盖端点，如 http://127.0.0.1:<port>/mcp")
    ap.add_argument("--token", help="覆盖 Bearer token")
    ap.add_argument("--timeout", type=float, default=180.0)
    sub = ap.add_subparsers(dest="mode", required=True)
    sub.add_parser("ping")
    sub.add_parser("tools")
    p_py = sub.add_parser("py", help="执行 Python 文件")
    p_py.add_argument("file")
    p_tool = sub.add_parser("tool", help="调用任意工具")
    p_tool.add_argument("name")
    p_tool.add_argument("json", nargs="?", default="{}")
    p_tool.add_argument("--args-file")
    args = ap.parse_args()

    conf = load_config(args.config, args.server)
    configured_url = conf.get("url", "")
    url = args.url or configured_url
    token = args.token
    if token is None:
        token = conf.get("token", "") if url == configured_url else ""
    if not url:
        print("没有端点：%s 里找不到 mcpServers.%s.url，也没有 --url" % (args.config, args.server),
              file=sys.stderr)
        return 1

    client = Client(url, token, args.timeout)
    try:
        if args.mode == "ping":
            res = client.call("ping", {})
        elif args.mode == "tools":
            data = client.rpc("tools/list", {})
            print(json.dumps(data.get("result", data), ensure_ascii=False, indent=2))
            return 0
        elif args.mode == "py":
            with open(args.file, encoding="utf-8") as f:
                code = f.read()
            res = client.call("exec_python",
                              {"code": code, "timeout_seconds": args.timeout},
                              timeout=args.timeout + 30)
        else:
            if args.args_file:
                with open(args.args_file, encoding="utf-8") as f:
                    payload = json.load(f)
            else:
                payload = json.loads(args.json)
            res = client.call(args.name, payload)
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:500]
        hint = "401 通常是 token 不对" if exc.code == 401 else "检查端点与会话状态"
        print("HTTP %s：%s（%s）" % (exc.code, detail, hint), file=sys.stderr)
        return 1
    except urllib.error.URLError as exc:
        print("连不上 %s：%s" % (url, exc.reason), file=sys.stderr)
        print("C4D 是否已打开、MCP 插件是否已启动、端口是否变了？", file=sys.stderr)
        return 1

    for text in res.get("text", []):
        print(text)
    if "other" in res:
        print("[binary parts: %s]" % ", ".join(res["other"]))
    if "structured" in res:
        print(json.dumps(res["structured"], ensure_ascii=False, indent=2))
    if res.get("isError"):
        if "error" in res:
            print(json.dumps(res["error"], ensure_ascii=False), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
