"""
全栈本地可视化服务器（零第三方依赖，支持 SSE 实时流式轨迹推送 + 多模型矩阵看板）
启动方式：python harness-lab/server.py
浏览器访问：http://127.0.0.1:8765
"""

import json
import os
import pathlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from eval_suite import TASKS
from harness_core import MiniHarness

ROOT = pathlib.Path(__file__).resolve().parent


def _load_reports() -> dict:
    """汇总 matrix_report.json 与 benchmark_report.json 供多模型看板渲染。"""
    entries = []
    matrix_path = ROOT / "matrix_report.json"
    if matrix_path.exists():
        data = json.loads(matrix_path.read_text(encoding="utf-8"))
        entries.extend(data.get("entries", []))

    bench_path = ROOT / "benchmark_report.json"
    if bench_path.exists() and not entries:
        b = json.loads(bench_path.read_text(encoding="utf-8"))
        for key in ("naive", "structured"):
            if key in b:
                r = b[key]
                entries.append(
                    {
                        "label": f"{r.get('model', 'gemini')} + {r.get('strategy', key)}",
                        "model": r.get("model", "gemini"),
                        "strategy": r.get("strategy", key),
                        "total_tasks": r.get("total_tasks", 10),
                        "passed": r.get("passed", 0),
                        "pass_at_1": r.get("pass_at_1", 0.0),
                        "avg_steps": r.get("avg_steps", 0.0),
                        "avg_tokens": r.get("avg_tokens", 0),
                        "p95_latency_sec": r.get("p95_latency_sec", 0.0),
                        "tokens_per_sec": r.get("tokens_per_sec", 0.0),
                        "format_errors": r.get("total_format_errors", 0),
                        "loop_breaks": r.get("total_loop_breaks", 0),
                        "tamper_blocks": 0,
                    }
                )
    return {"entries": entries, "total_benchmark_tasks": len(TASKS)}


class Handler(BaseHTTPRequestHandler):
    def _send_json(self, payload: dict, status: int = 200):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_sse(self, event: str, payload: dict):
        chunk = f"event: {event}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n".encode("utf-8")
        self.wfile.write(chunk)
        self.wfile.flush()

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
            self._send_json({"tasks": items, "count": len(items)})
            return

        if self.path == "/api/reports":
            self._send_json(_load_reports())
            return

        self.send_error(404, "Not Found")

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length).decode("utf-8") if length else "{}"
        req = json.loads(raw)

        if self.path == "/api/run":
            try:
                harness = MiniHarness(
                    task_id=req.get("task_id", "01_pricing"),
                    mode=req.get("mode", "demo"),
                    strategy=req.get("strategy", "structured"),
                    api_base=req.get("api_base", ""),
                    api_key=req.get("api_key", "EMPTY"),
                    model=req.get("model", "gemini-3.5-flash-lite"),
                )
                self._send_json(harness.run())
            except Exception as exc:
                self._send_json({"error": str(exc)}, status=500)
            return

        if self.path == "/api/run_stream":
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "close")
            self.close_connection = True
            self.end_headers()
            try:
                harness = MiniHarness(
                    task_id=req.get("task_id", "01_pricing"),
                    mode=req.get("mode", "demo"),
                    strategy=req.get("strategy", "structured"),
                    api_base=req.get("api_base", ""),
                    api_key=req.get("api_key", "EMPTY"),
                    model=req.get("model", "gemini-3.5-flash-lite"),
                )
                self._send_sse("start", {"task_id": harness.task["id"], "strategy": harness.strategy})
                result = harness.run(on_step=lambda rec: self._send_sse("step", rec))
                self._send_sse("done", result)
            except Exception as exc:
                self._send_sse("error", {"error": str(exc)})
            return

        self.send_error(404, "Not Found")

    def log_message(self, fmt, *args):
        pass


def main():
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "8765"))
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"Mini Agent Harness 全栈实验室已启动: http://127.0.0.1:{port} (共 {len(TASKS)} 题基准)")
    server.serve_forever()


if __name__ == "__main__":
    main()
