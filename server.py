"""
零依赖本地可视化服务器（Python 标准库 http.server）
启动方式：python harness-lab/server.py
浏览器访问：http://127.0.0.1:8765
"""

import json
import pathlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from eval_suite import TASKS
from harness_core import MiniHarness

ROOT = pathlib.Path(__file__).resolve().parent


class Handler(BaseHTTPRequestHandler):
    def _send_json(self, payload: dict, status: int = 200):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path in {"/", "/index.html"}:
            html = (ROOT / "index.html").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.end_headers()
            self.wfile.write(html)
            return

        if self.path == "/api/tasks":
            items = [
                {"id": t["id"], "title": t["title"], "prompt": t["prompt"]}
                for t in TASKS.values()
            ]
            self._send_json({"tasks": items})
            return

        self.send_error(404, "Not Found")

    def do_POST(self):
        if self.path == "/api/run":
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode("utf-8") if length else "{}"
            req = json.loads(raw)
            task_id = req.get("task_id", "01_pricing")
            mode = req.get("mode", "demo")
            strategy = req.get("strategy", "structured")
            api_base = req.get("api_base", "")
            api_key = req.get("api_key", "EMPTY")
            model = req.get("model", "gemini-2.5-flash")
            try:
                harness = MiniHarness(
                    task_id=task_id,
                    mode=mode,
                    strategy=strategy,
                    api_base=api_base,
                    api_key=api_key,
                    model=model,
                )
                result = harness.run()
                self._send_json(result)
            except Exception as exc:
                self._send_json({"error": str(exc)}, status=500)
            return

        self.send_error(404, "Not Found")

    def log_message(self, fmt, *args):
        pass


def main():
    port = 8765
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"Mini Agent Harness 可视化实验室已启动: http://127.0.0.1:{port}")
    print("按 Ctrl+C 停止。")
    server.serve_forever()


if __name__ == "__main__":
    main()
