"""
极简 Agent Harness 核心引擎（支持 Naive vs Structured 双策略 A/B 对比）
===================================================================
支持两种 Harness 策略，直接用于量化对比 Harness 工程优化对 Pass@1 的真实提升：
1. strategy="naive"（基线组）：
   - 极简提示词，不强制先跑测试
   - 读文件不带行号
   - 无死循环检测与格式纠错重试
2. strategy="structured"（改进组）：
   - 显式引导「先跑单测 -> 读带行号源码 -> 精准替换 -> 重跑验证 -> finish」
   - 读文件带行号，edit_file 失败时返回明确纠错提示
   - 内置死循环检测（连续调用相同工具+参数时主动注入纠偏提示）
   - JSON 解析失败时自动注入格式纠错反馈，不直接中断任务
"""

import json
import pathlib
import tempfile
import time
from typing import Any

from eval_suite import TASKS
from sandbox_tools import Sandbox


NAIVE_SYSTEM_PROMPT = """你是代码修复助手。每次回复一个 JSON：
{"thought": "简短思考", "tool": "工具名", "args": {}}
工具：read_file(path), edit_file(path, old_str, new_str), run_tests(cmd), finish(summary)。"""

STRUCTURED_SYSTEM_PROMPT = """你是一个运行在严格 Agent Harness 中的软件工程智能体。
每次回复必须且只能输出一个合法 JSON 对象（不要输出 Markdown 代码块以外的多余解释）：
{"thought": "基于当前观察的推理", "tool": "工具名", "args": {参数字典}}

标准工程工作流：
1. 先调用 run_tests(cmd="test_solution.py") 复现失败原因；
2. 再调用 read_file(path="源码文件") 查看带行号的精确代码；
3. 调用 edit_file(path, old_str, new_str) 做最小精准修改（old_str 必须与文件内容完全逐字匹配）；
4. 再次调用 run_tests 验证直到返回 [exit_code=0]；
5. 确认测试全部通过后，再调用 finish(summary="...")。

可用工具：
- list_files: args={}
- read_file: args={"path": "文件名"}
- edit_file: args={"path": "文件名", "old_str": "原文本", "new_str": "替换文本"}
- run_tests: args={"cmd": "test_solution.py"}
- finish: args={"summary": "修复总结"}"""


class MiniHarness:
    def __init__(
        self,
        task_id: str,
        mode: str = "demo",
        strategy: str = "structured",
        api_base: str = "",
        api_key: str = "EMPTY",
        model: str = "gemini-2.5-flash",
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
        self.sandbox = Sandbox(self.tmpdir)
        for fname, content in self.task["files"].items():
            (self.tmpdir / fname).write_text(content, encoding="utf-8")

        sys_prompt = STRUCTURED_SYSTEM_PROMPT if strategy == "structured" else NAIVE_SYSTEM_PROMPT
        self.messages: list[dict[str, str]] = [
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": self.task["prompt"]},
        ]
        self.trace: list[dict[str, Any]] = []
        self.loop_breaks = 0
        self.format_errors = 0

    def _call_llm(self, step_idx: int) -> tuple[dict[str, Any] | None, str]:
        if self.mode == "demo":
            demo = self.task.get("demo_steps")
            if demo:
                return demo[min(step_idx, len(demo) - 1)], ""
            return {"thought": "离线演示模式仅内置首题脚本，请切换到真实 API 模式跑全部 10 题。", "tool": "finish", "args": {"summary": "demo placeholder"}}, ""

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
                with urllib.request.urlopen(req, timeout=60) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                break
            except urllib.error.HTTPError as e:
                if e.code in {429, 500, 502, 503, 504} and attempt < 4:
                    time.sleep(min(2 ** (attempt + 1), 16))
                    continue
                raise
        raw_text = (data["choices"][0]["message"].get("content") or "").strip()
        start, end = raw_text.find("{"), raw_text.rfind("}")
        if start != -1 and end != -1:
            try:
                return json.loads(raw_text[start : end + 1]), raw_text
            except json.JSONDecodeError:
                pass
        return None, raw_text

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
                return self.sandbox.edit_file(
                    str(args.get("path", "") or ""),
                    str(args.get("old_str", "") or ""),
                    str(args.get("new_str", "") or ""),
                )
            if tool == "run_tests":
                return self.sandbox.run_tests(str(args.get("cmd", "test_solution.py") or "test_solution.py"))
            if tool == "finish":
                return f"DONE: {args.get('summary', '')}"
            return f"ERROR: 未知工具 {tool}"
        except Exception as e:
            return f"TOOL_ERROR: {e}"

    def run(self) -> dict[str, Any]:
        t0 = time.time()
        finished = False
        last_signature = None
        repeat_count = 0

        for step in range(self.max_steps):
            action, raw_text = self._call_llm(step)

            # 格式纠错护栏
            if action is None:
                self.format_errors += 1
                if self.strategy == "naive":
                    self.trace.append(
                        {
                            "step": step + 1,
                            "thought": "JSON 解析失败（Naive 模式直接终止）",
                            "tool": "parse_error",
                            "args": {},
                            "observation": raw_text[:400],
                            "files_snapshot": {f: (self.tmpdir / f).read_text(encoding="utf-8") for f in self.task["files"]},
                        }
                    )
                    break
                obs = "HARNESS_ERROR: 你的输出不是合法 JSON，请严格只输出一个 JSON 对象：{\"thought\":..., \"tool\":..., \"args\":{...}}"
                self.messages.append({"role": "assistant", "content": raw_text})
                self.messages.append({"role": "user", "content": obs})
                self.trace.append(
                    {
                        "step": step + 1,
                        "thought": "输出格式异常，触发 Harness 格式纠错重试",
                        "tool": "format_guard",
                        "args": {},
                        "observation": obs,
                        "files_snapshot": {f: (self.tmpdir / f).read_text(encoding="utf-8") for f in self.task["files"]},
                    }
                )
                continue

            thought = action.get("thought", "")
            tool = action.get("tool", "")
            args = action.get("args", {}) if isinstance(action.get("args"), dict) else {}

            # 死循环检测护栏（仅 structured 模式启用）
            sig = (tool, json.dumps(args, sort_keys=True, ensure_ascii=False))
            if self.strategy == "structured" and sig == last_signature:
                repeat_count += 1
            else:
                repeat_count = 0
                last_signature = sig

            if self.strategy == "structured" and repeat_count >= 1 and tool != "finish":
                self.loop_breaks += 1
                observation = (
                    "HARNESS_GUARDRAIL: 检测到你连续重复调用相同工具与参数。"
                    "请不要重复无效动作，请换一个工具（例如先 read_file 核对最新代码，或修改 edit_file 的 old_str）。"
                )
            else:
                observation = self._exec_tool(tool, args)

            self.messages.append({"role": "assistant", "content": json.dumps(action, ensure_ascii=False)})
            self.messages.append({"role": "user", "content": f"[OBSERVATION]\n{observation}"})

            self.trace.append(
                {
                    "step": step + 1,
                    "thought": thought,
                    "tool": tool,
                    "args": args,
                    "observation": observation,
                    "files_snapshot": {
                        f: (self.tmpdir / f).read_text(encoding="utf-8")
                        for f in self.task["files"]
                    },
                }
            )
            if tool == "finish":
                finished = True
                break

        final_eval = self.sandbox.run_tests("test_solution.py")
        passed = "[exit_code=0]" in final_eval

        return {
            "task_id": self.task["id"],
            "task_title": self.task["title"],
            "mode": self.mode,
            "strategy": self.strategy,
            "passed": passed,
            "finished_normally": finished,
            "total_steps": len(self.trace),
            "format_errors": self.format_errors,
            "loop_breaks": self.loop_breaks,
            "elapsed_sec": round(time.time() - t0, 3),
            "final_eval_output": final_eval,
            "trace": self.trace,
        }
