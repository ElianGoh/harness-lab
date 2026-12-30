"""
沙箱环境与工具层（对标 SWE-agent / OpenHands 的 ACI: Agent-Computer Interface）
==========================================================================
Harness 最核心的工程问题之一：
怎么设计 Agent 能调用的工具，既让它干活顺手，又保证：
1. 只能改沙箱目录里的文件（路径隔离）
2. 超长输出会被截断（防止撑爆 LLM 上下文窗口）
3. 命令超时会自动终止（防止 Agent 写出死循环卡死整个评测）
"""

import pathlib
import subprocess
import sys


MAX_OUTPUT_CHARS = 2000


class Sandbox:
    def __init__(self, workdir: pathlib.Path):
        self.workdir = workdir.resolve()
        self.workdir.mkdir(parents=True, exist_ok=True)

    def _safe_path(self, rel_path: str) -> pathlib.Path:
        target = (self.workdir / rel_path).resolve()
        if not str(target).startswith(str(self.workdir)):
            raise ValueError(f"安全拦截：禁止访问沙箱外路径 {rel_path}")
        return target

    def list_files(self) -> str:
        files = sorted(
            str(p.relative_to(self.workdir)).replace("\\", "/")
            for p in self.workdir.rglob("*")
            if p.is_file() and "__pycache__" not in p.parts
        )
        return "\n".join(files) if files else "(空目录)"

    def read_file(self, path: str) -> str:
        if not path:
            return "ERROR: 缺少 path 参数，请指定具体文件名。"
        target = self._safe_path(path)
        if not target.is_file():
            return f"ERROR: 文件不存在或不是普通文件: {path}"
        lines = target.read_text(encoding="utf-8").splitlines()
        numbered = [f"{i + 1:3d} | {line}" for i, line in enumerate(lines)]
        return "\n".join(numbered)

    def edit_file(self, path: str, old_str: str, new_str: str) -> str:
        if not path:
            return "ERROR: 缺少 path 参数，请指定要修改的文件名。"
        target = self._safe_path(path)
        if not target.is_file():
            return f"ERROR: 文件不存在或不是普通文件: {path}"
        content = target.read_text(encoding="utf-8")
        if old_str not in content:
            return f"ERROR: 未在 {path} 中找到目标片段，请先 read_file 核对精确文本。"
        updated = content.replace(old_str, new_str, 1)
        target.write_text(updated, encoding="utf-8")
        return f"OK: 已成功更新 {path}"

    def run_tests(self, cmd: str = "test_solution.py") -> str:
        """在沙箱中运行单元测试，带超时与输出截断保护。"""
        try:
            proc = subprocess.run(
                [sys.executable, "-m", "unittest", cmd],
                cwd=str(self.workdir),
                capture_output=True,
                text=True,
                timeout=8,
            )
            out = (proc.stdout + "\n" + proc.stderr).strip()
            if len(out) > MAX_OUTPUT_CHARS:
                out = out[:MAX_OUTPUT_CHARS] + "\n... [输出过长，已被 Harness 截断]"
            return f"[exit_code={proc.returncode}]\n{out}"
        except subprocess.TimeoutExpired:
            return "[exit_code=124] ERROR: 命令执行超时（>8s），已被 Harness 强制终止。"
