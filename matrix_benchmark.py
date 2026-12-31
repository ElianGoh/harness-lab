"""
多模型 × 多策略对照矩阵自动评测引擎（对标 Inspect AI Matrix Eval）
=================================================================
一次运行多个 (模型 × Harness策略) 组合，量化对比：
- Pass@1 (%)
- 平均步数 (Avg Steps)
- 平均单题 Token 消耗 (Avg Tokens)
- P95 单步推理延迟 (P95 Latency, s)
- 生成吞吐 (Throughput, tokens/s)
- 格式纠偏 / 死循环熔断 / 考卷防篡改拦截次数

用法示例（在实验室双卡 4090 启动 vLLM 后一键跑 30 题矩阵）：
  python harness-lab/matrix_benchmark.py --limit 30 --runs \
    "Base-14B+Naive|http://100.102.4.8:8000/v1|EMPTY|qwen2.5-coder-14b|naive" \
    "Base-14B+Structured|http://100.102.4.8:8000/v1|EMPTY|qwen2.5-coder-14b|structured" \
    "7B-LoRA+Structured|http://100.102.4.8:8000/v1|EMPTY|roboagent-lora|structured"
"""

import argparse
import json
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from eval_suite import TASKS
from harness_core import MiniHarness, _p95


def eval_entry(label: str, api_base: str, api_key: str, model: str, strategy: str, task_ids: list[str], max_steps: int) -> dict:
    print(f"\n>>> 运行矩阵项: {label} (model={model}, strategy={strategy}, tasks={len(task_ids)})")
    rows = []
    all_latencies = []
    total_prompt_tok = 0
    total_comp_tok = 0
    total_llm_sec = 0.0

    for tid in task_ids:
        print(f"  [{label}] {tid} ...", end=" ", flush=True)
        h = MiniHarness(
            task_id=tid,
            mode="api",
            strategy=strategy,
            api_base=api_base,
            api_key=api_key,
            model=model,
            max_steps=max_steps,
        )
        r = h.run()
        all_latencies.extend(h.llm_latencies)
        total_prompt_tok += r["prompt_tokens"]
        total_comp_tok += r["completion_tokens"]
        total_llm_sec += sum(h.llm_latencies)
        print(f"{'PASS' if r['passed'] else 'FAIL'} | steps={r['total_steps']} | tok={r['total_tokens']} | p95={r['p95_latency_sec']}s")
        rows.append(
            {
                "task_id": tid,
                "passed": r["passed"],
                "steps": r["total_steps"],
                "total_tokens": r["total_tokens"],
                "p95_latency_sec": r["p95_latency_sec"],
                "format_errors": r["format_errors"],
                "loop_breaks": r["loop_breaks"],
                "tamper_blocks": r["tamper_blocks"],
            }
        )

    n = len(rows)
    passed = sum(1 for x in rows if x["passed"])
    return {
        "label": label,
        "model": model,
        "strategy": strategy,
        "total_tasks": n,
        "passed": passed,
        "pass_at_1": round(passed / n * 100, 1) if n else 0.0,
        "avg_steps": round(sum(x["steps"] for x in rows) / n, 2) if n else 0.0,
        "avg_tokens": round((total_prompt_tok + total_comp_tok) / n, 1) if n else 0.0,
        "p95_latency_sec": _p95(all_latencies),
        "tokens_per_sec": round(total_comp_tok / total_llm_sec, 1) if total_llm_sec > 0 else 0.0,
        "format_errors": sum(x["format_errors"] for x in rows),
        "loop_breaks": sum(x["loop_breaks"] for x in rows),
        "tamper_blocks": sum(x["tamper_blocks"] for x in rows),
        "details": rows,
    }


def main():
    parser = argparse.ArgumentParser(description="多模型 × 多策略 Harness 矩阵评测台")
    parser.add_argument(
        "--runs",
        nargs="+",
        required=True,
        help="每项格式: '显示名|api_base|api_key|model|strategy(naive或structured)'",
    )
    parser.add_argument("--limit", type=int, default=30, help="评测题数上限（最多 30 题）")
    parser.add_argument("--max_steps", type=int, default=8)
    parser.add_argument("--out", type=str, default="harness-lab/matrix_report.json")
    args = parser.parse_args()

    task_ids = list(TASKS.keys())[: args.limit]
    entries = []
    for spec in args.runs:
        parts = spec.split("|")
        if len(parts) != 5:
            raise SystemExit(f"格式错误，需 5 段用 | 分隔: {spec}")
        label, api_base, api_key, model, strategy = parts
        entries.append(eval_entry(label, api_base, api_key, model, strategy, task_ids, args.max_steps))

    report = {
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "task_count": len(task_ids),
        "entries": entries,
    }
    out_path = pathlib.Path(args.out)
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n" + "=" * 92)
    print("| 方案 (Model + Harness) | Pass@1 | 通过数 | 平均步数 | 均耗Token | P95延迟(s) | 吞吐(tok/s) | 纠偏/熔断/防篡改 |")
    print("| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |")
    for e in entries:
        print(
            f"| {e['label']} | **{e['pass_at_1']}%** | {e['passed']}/{e['total_tasks']} | "
            f"{e['avg_steps']} | {e['avg_tokens']} | {e['p95_latency_sec']} | {e['tokens_per_sec']} | "
            f"{e['format_errors']}/{e['loop_breaks']}/{e['tamper_blocks']} |"
        )
    print("=" * 92)
    print(f"矩阵报告已保存至: {out_path}（打开 Web 看板可自动渲染对比图）")


if __name__ == "__main__":
    main()
