"""
10 题 A/B 对比自动跑分脚本（对标 Inspect AI 批量 Benchmark）
============================================================
一键对比 Naive Harness vs Structured Harness 在全部 10 道真实 Python 修 Bug 题上的：
- Pass@1 通过率
- 平均步数
- 格式错误数 / 死循环熔断次数
- 逐题通过明细，并导出 benchmark_report.json

用法示例（免费 Gemini API Key）：
  python harness-lab/benchmark.py --provider gemini --api_key YOUR_GEMINI_KEY --model gemini-2.5-flash

用法示例（本地/实验室 vLLM）：
  python harness-lab/benchmark.py --api_base http://100.102.4.8:8000/v1 --model roboagent --api_key EMPTY
"""

import argparse
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from eval_suite import TASKS
from harness_core import MiniHarness


PROVIDER_BASES = {
    "gemini": "https://generativelanguage.googleapis.com/v1beta/openai/",
    "deepseek": "https://api.deepseek.com/v1",
    "openai": "https://api.openai.com/v1",
}


def run_suite(strategy: str, api_base: str, api_key: str, model: str, max_steps: int) -> dict:
    results = []
    for task_id in TASKS:
        print(f"  [{strategy:10s}] 运行 {task_id} ...", end=" ", flush=True)
        h = MiniHarness(
            task_id=task_id,
            mode="api",
            strategy=strategy,
            api_base=api_base,
            api_key=api_key,
            model=model,
            max_steps=max_steps,
        )
        r = h.run()
        status = "PASS" if r["passed"] else "FAIL"
        print(f"{status} (steps={r['total_steps']}, time={r['elapsed_sec']}s)")
        results.append(
            {
                "task_id": task_id,
                "passed": r["passed"],
                "steps": r["total_steps"],
                "format_errors": r["format_errors"],
                "loop_breaks": r["loop_breaks"],
                "elapsed_sec": r["elapsed_sec"],
            }
        )

    n = len(results)
    passed_cnt = sum(1 for x in results if x["passed"])
    return {
        "strategy": strategy,
        "model": model,
        "total_tasks": n,
        "passed": passed_cnt,
        "pass_at_1": round(passed_cnt / n * 100, 1),
        "avg_steps": round(sum(x["steps"] for x in results) / n, 2),
        "total_format_errors": sum(x["format_errors"] for x in results),
        "total_loop_breaks": sum(x["loop_breaks"] for x in results),
        "details": results,
    }


def main():
    parser = argparse.ArgumentParser(description="10 题 Agent Harness A/B 自动跑分台")
    parser.add_argument("--provider", choices=["gemini", "deepseek", "openai", "custom"], default="gemini")
    parser.add_argument("--api_base", type=str, default="")
    parser.add_argument("--api_key", type=str, required=True)
    parser.add_argument("--model", type=str, default="gemini-2.5-flash")
    parser.add_argument("--max_steps", type=int, default=8)
    parser.add_argument("--out", type=str, default="harness-lab/benchmark_report.json")
    args = parser.parse_args()

    api_base = args.api_base or PROVIDER_BASES.get(args.provider, "")
    if not api_base:
        raise SystemExit("请指定 --api_base 或有效的 --provider")

    print("=" * 60)
    print(f"开始 10 题 A/B Benchmark | 模型: {args.model} | API: {api_base}")
    print("=" * 60)

    naive_res = run_suite("naive", api_base, args.api_key, args.model, args.max_steps)
    struct_res = run_suite("structured", api_base, args.api_key, args.model, args.max_steps)

    report = {"naive": naive_res, "structured": struct_res}
    out_path = pathlib.Path(args.out)
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n" + "=" * 60)
    print("| Harness 策略 | Pass@1 | 通过题数 | 平均步数 | 格式纠错 | 死循环熔断 |")
    print("| :--- | :---: | :---: | :---: | :---: | :---: |")
    for r in [naive_res, struct_res]:
        print(
            f"| {r['strategy']} | **{r['pass_at_1']}%** | {r['passed']}/{r['total_tasks']} | "
            f"{r['avg_steps']} | {r['total_format_errors']} | {r['total_loop_breaks']} |"
        )
    print("=" * 60)
    print(f"详细报告已保存至: {out_path}")


if __name__ == "__main__":
    main()
