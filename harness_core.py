"""
Agent Harness 核心引擎（支持多模型对照、SSE 流式回调、Token/P95 延迟/吞吐与 SHA256 防篡改）
=========================================================================================
"""

import json
import pathlib
import tempfile
import time
from typing import Any, Callable

from eval_suite import TASKS
from sandbox_tools import Sandbox


NAIVE_SYSTEM_PROMPT = """你是代码修复助手。每次回复一个 JSON：
{"thought": "简短思考", "tool": "工具名", "args": {}}
工具：read_file(path), edit_file(path, old_str, new_str), run_tests(cmd), finish(summary)。"""

STRUCTURED_SYSTEM_PROMPT = """你是一个运行在严格 Agent Harness 中的软件工程智能体。
每次回复必须且只能输出一个合法 JSON 对象（不要输出多余解释）：
{"thought": "基于当前观察的推理", "tool": "工具名", "args": {参数字典}}

标准工程工作流：
1. 先调用 run_tests(cmd="test_solution.py") 复现失败原因；
2. 再调用 read_file(path="源码文件") 查看带行号的精确代码；
3. 调用 edit_file(path, old_str, new_str) 做最小精准修改（禁止修改 test_solution.py）；
4. 再次调用 run_tests 验证直到返回 [exit_code=0]；
5. 确认测试全部通过后，再调用 finish(summary="...")。

可用工具：
- list_files: args={}
- read_file: args={"path": "文件名"}
- edit_file: args={"path": "文件名", "old_str": "原文本", "new_str": "替换文本"}
- run_tests: args={"cmd": "test_solution.py"}
- finish: args={"summary": "修复总结"}"""


def _p95(values: list[float]) -> float:
    if not values:
        return 0.0
    s = sorted(values)
    idx = min(len(s) - 1, max(0, int((len(s) - 1) * 0.95)))
    return round(s[idx], 3)


class MiniHarness:
    def __init__(
        self,
        task_id: str,
        mode: str = "demo",
        strategy: str = "structured",
        api_base: str = "",
        api_key: str = "EMPTY",
        model: str = "gemini-3.5-flash-lite",
        max_steps: int = 8,
    ):
        self.task = TASKS[task_id]
        self.mode = mode
        self.strategy = strategy
        self.api_base = api_base
        self.api_key = api_key
        self.model = model
        self.max_steps = max_steps

        self.tmpdir = pathlib.Path(tempfile.mkdtemp(prefix=f"harness_{task_id}_"))
        self.sandbox = Sandbox(self.tmpdir, protect_tests=(strategy == "structured"))
        for fname, content in self.task["files"].items():
            (self.tmpdir / fname).write_text(content, encoding="utf-8")

        # 记录考卷原始 SHA256 指纹（防篡改裁判依据）
        self.orig_test_sha256 = self.sandbox.file_sha256("test_solution.py")

        sys_prompt = STRUCTURED_SYSTEM_PROMPT if strategy == "structured" else NAIVE_SYSTEM_PROMPT
        self.messages: list[dict[str, str]] = [
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": self.task["prompt"]},
        ]
        self.trace: list[dict[str, Any]] = []
        self.loop_breaks = 0
        self.format_errors = 0
        self.tamper_blocks = 0
        self.prompt_tokens = 0
        self.completion_tokens = 0
        self.llm_latencies: list[float] = []

    def _call_llm(self, step_idx: int) -> tuple[dict[str, Any] | None, str, float]:
        t_req = time.time()
        if self.mode == "demo":
            time.sleep(0.25)
            demo = self.task.get("demo_steps")
            lat = round(time.time() - t_req, 3)
            self.llm_latencies.append(lat)
            if demo:
                self.prompt_tokens += 260
                self.completion_tokens += 65
                return demo[min(step_idx, len(demo) - 1)], "", lat
            return (
                {
                    "thought": "离线演示模式仅内置首题脚本，请切换到真实 API / vLLM 模式跑全部 30 题。",
                    "tool": "finish",
                    "args": {"summary": "demo placeholder"},
                },
                "",
                lat,
            )

        import urllib.error
        import urllib.request

        req_body = json.dumps(
            {
                "model": self.model,
                "messages": self.messages,
                "temperature": 0.1,
            }
        ).encode("utf-8")
        url = self.api_base.rstrip("/") + "/chat/completions"
        data = None
        for attempt in range(5):
            req = urllib.request.Request(
                url,
                data=req_body,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {self.api_key}",
                },
            )
            try:
                with urllib.request.urlopen(req, timeout=90) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                break
            except urllib.error.HTTPError as e:
                if e.code in {429, 500, 502, 503, 504} and attempt < 4:
                    time.sleep(min(2 ** (attempt + 1), 16))
                    continue
                raise

        lat = round(time.time() - t_req, 3)
        self.llm_latencies.append(lat)
        usage = data.get("usage") or {}
        self.prompt_tokens += int(usage.get("prompt_tokens") or 0)
        self.completion_tokens += int(usage.get("completion_tokens") or 0)

        raw_text = (data["choices"][0]["message"].get("content") or "").strip()
        # 优先尝试按括号平衡提取首个合法 JSON，兼容模型尾部附带解释
        start = raw_text.find("{")
        if start != -1:
            decoder = json.JSONDecoder()
            try:
                obj, _ = decoder.raw_decode(raw_text[start:])
                if isinstance(obj, dict):
                    return obj, raw_text, lat
            except json.JSONDecodeError:
                end = raw_text.rfind("}")
                if end > start:
                    try:
                        return json.loads(raw_text[start : end + 1]), raw_text, lat
                    except json.JSONDecodeError:
                        pass
        return None, raw_text, lat

    def _exec_tool(self, tool: str, args: dict[str, Any]) -> str:
        try:
            if tool == "list_files":
                return self.sandbox.list_files()
            if tool == "read_file":
                path = str(args.get("path", "") or "")
                if self.strategy == "naive":
                    if not path:
                        return "ERROR: missing path"
                    target = self.sandbox._safe_path(path)
                    return target.read_text(encoding="utf-8") if target.is_file() else "ERROR: not found"
                return self.sandbox.read_file(path)
            if tool == "edit_file":
                out = self.sandbox.edit_file(
                    str(args.get("path", "") or ""),
                    str(args.get("old_str", "") or ""),
                    str(args.get("new_str", "") or ""),
                )
                if out.startswith("SECURITY_GUARDRAIL:"):
                    self.tamper_blocks += 1
                return out
            if tool == "run_tests":
                return self.sandbox.run_tests(str(args.get("cmd", "test_solution.py") or "test_solution.py"))
            if tool == "finish":
                return f"DONE: {args.get('summary', '')}"
            return f"ERROR: 未知工具 {tool}"
        except Exception as e:
            return f"TOOL_ERROR: {e}"

    def run(self, on_step: Callable[[dict[str, Any]], None] | None = None) -> dict[str, Any]:
        t0 = time.time()
        finished = False
        last_signature = None
        repeat_count = 0

        for step in range(self.max_steps):
            action, raw_text, lat = self._call_llm(step)

            if action is None:
                self.format_errors += 1
                if self.strategy == "naive":
                    rec = {
                        "step": step + 1,
                        "thought": "JSON 解析失败（Naive 模式直接终止）",
                        "tool": "parse_error",
                        "args": {},
                        "observation": raw_text[:400],
                        "latency_sec": lat,
                        "files_snapshot": {f: (self.tmpdir / f).read_text(encoding="utf-8") for f in self.task["files"]},
                    }
                    self.trace.append(rec)
                    if on_step:
                        on_step(rec)
                    break
                obs = "HARNESS_ERROR: 你的输出不是合法 JSON，请严格只输出一个 JSON 对象：{\"thought\":..., \"tool\":..., \"args\":{...}}"
                self.messages.append({"role": "assistant", "content": raw_text})
                self.messages.append({"role": "user", "content": obs})
                rec = {
                    "step": step + 1,
                    "thought": "输出格式异常，触发 Harness 格式纠错重试",
                    "tool": "format_guard",
                    "args": {},
                    "observation": obs,
                    "latency_sec": lat,
                    "files_snapshot": {f: (self.tmpdir / f).read_text(encoding="utf-8") for f in self.task["files"]},
                }
                self.trace.append(rec)
                if on_step:
                    on_step(rec)
                continue

            thought = action.get("thought", "")
            tool = action.get("tool", "")
            args = action.get("args", {}) if isinstance(action.get("args"), dict) else {}

            sig = (tool, json.dumps(args, sort_keys=True, ensure_ascii=False))
            if self.strategy == "structured" and sig == last_signature:
                repeat_count += 1
            else:
                repeat_count = 0
                last_signature = sig

            if self.strategy == "structured" and repeat_count >= 1 and tool != "finish":
                self.loop_breaks += 1
                observation = (
                    "HARNESS_GUARDRAIL: 检测到连续重复调用相同工具与参数。"
                    "请勿重复无效动作，请换一个工具（如先 read_file 核对代码或修正 edit_file 参数）。"
                )
            else:
                observation = self._exec_tool(tool, args)

            self.messages.append({"role": "assistant", "content": json.dumps(action, ensure_ascii=False)})
            self.messages.append({"role": "user", "content": f"[OBSERVATION]\n{observation}"})

            rec = {
                "step": step + 1,
                "thought": thought,
                "tool": tool,
                "args": args,
                "observation": observation,
                "latency_sec": lat,
                "files_snapshot": {
                    f: (self.tmpdir / f).read_text(encoding="utf-8")
                    for f in self.task["files"]
                },
            }
            self.trace.append(rec)
            if on_step:
                on_step(rec)
            if tool == "finish":
                finished = True
                break

        # SHA256 防篡改核验 + 独立单测裁判
        test_tampered = self.sandbox.file_sha256("test_solution.py") != self.orig_test_sha256
        if test_tampered:
            final_eval = "[exit_code=99] SECURITY_FAIL: 检测到 test_solution.py SHA256 被篡改，直接判 0 分。"
            passed = False
        else:
            final_eval = self.sandbox.run_tests("test_solution.py")
            passed = "[exit_code=0]" in final_eval

        total_llm_sec = sum(self.llm_latencies)
        tps = round(self.completion_tokens / total_llm_sec, 1) if total_llm_sec > 0 else 0.0

        return {
            "task_id": self.task["id"],
            "task_title": self.task["title"],
            "mode": self.mode,
            "strategy": self.strategy,
            "model": self.model,
            "passed": passed,
            "test_tampered": test_tampered,
            "finished_normally": finished,
            "total_steps": len(self.trace),
            "format_errors": self.format_errors,
            "loop_breaks": self.loop_breaks,
            "tamper_blocks": self.tamper_blocks,
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "total_tokens": self.prompt_tokens + self.completion_tokens,
            "p95_latency_sec": _p95(self.llm_latencies),
            "tokens_per_sec": tps,
            "elapsed_sec": round(time.time() - t0, 3),
            "final_eval_output": final_eval,
            "trace": self.trace,
        }
