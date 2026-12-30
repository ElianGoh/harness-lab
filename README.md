# Mini Agent Harness Lab (`harness-lab`)

一个轻量、零第三方依赖、带浏览器单步可视化调试台与 10 题 A/B 自动评测集的 **Coding Agent Harness** 工程实验项目。

对标并浓缩了 5 个主流开源 Agent Harness 项目的核心思想：
- **`mini-SWE-agent`**：极简主循环（`OBSERVE → THINK → ACT → SANDBOX → EVAL`）
- **`SWE-agent`**：Agent-Computer Interface（ACI）设计（带行号读文件、精准片段替换、超时与输出截断）
- **`OpenHands`**：隔离工作区与防御式工具调用（路径越界拦截、参数校验、异常隔离）
- **`LangGraph`**：显式状态流、格式异常纠偏护栏与死循环检测
- **`Inspect AI`**：10 题真实 Python Bug 修复 Benchmark + 独立单元测试裁判 + A/B 量化对比

---

## 系统架构

```mermaid
flowchart LR
    T["Task Prompt + 独立隔离沙箱"] --> L["LLM Policy (思考 + JSON 工具调用)"]
    L --> G{"Harness 护栏\n格式纠偏 / 死循环检测 / 429-503退避"}
    G -- "异常" --> L
    G -- "合法调用" --> S["Sandbox ACI\nlist / read(行号) / edit / unittest(8s超时+截断)"]
    S -- "Observation" --> L
    L -- "finish / max_steps" --> E["独立单元测试裁判 (Auto Eval)\n输出 Pass@1 与完整轨迹"]
```

---

## 10 题 A/B 实测对比结果

在同一模型 **`gemini-3.5-flash-lite`**、同一套 10 道 Python Bug 修复基准题（[eval_suite.py](eval_suite.py)）、`max_steps=8` 条件下，**完全不修改模型参数，仅优化 Harness 策略**，实测结果如下（完整数据见 [benchmark_report.json](benchmark_report.json)）：

| Harness 策略 | Pass@1 | 通过题数 | 平均步数 | 格式异常 / 护栏纠偏 | 核心差异 |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **`naive`（基线组）** | **10.0%** | 1 / 10 | 3.7 | 7 次解析异常直接失败 | 无行号、无格式纠偏、无死循环检测 |
| **`structured`（改进组）** | **90.0%** | **9 / 10** | 6.8 | **10 次格式异常全部拉回** | 强制先单测后修改 + 行号 ACI + 格式纠偏 + 异常隔离 + 429/503 退避 |

### 实测中定位并修复的 3 个典型 Harness 工程问题
1. **格式漂移导致早停**：基线组 7/10 题目因模型输出非严格 JSON 直接中断；改进组注入结构化纠错提示后，10 次格式异常全部成功拉回。
2. **非法工具参数引发宿主机崩溃**：实测第 3 题时模型传入空字符串 `path=""`，导致 Windows 下试图将目录当作文件读取并抛出 `PermissionError` 终止整个评测；通过工具层 `is_file()` 校验与统一 `try/except` 异常转 Observation 彻底隔离。
3. **API 限流抖动**：实测过程中触发 `HTTP 503 Service Unavailable`，为 LLM 调用层增加 429/500/502/503/504 指数退避重试，保障批量 Benchmark 稳定收敛。

---

## 快速开始

### 1. 启动零依赖本地可视化调试台（支持离线单步回放）
```bash
python server.py
# 浏览器打开 http://127.0.0.1:8765
```

### 2. 运行 10 题 A/B 对比 Benchmark（支持 Gemini / DeepSeek / OpenAI / vLLM）
```bash
# 使用 Gemini API
python benchmark.py --provider gemini --api_key YOUR_API_KEY --model gemini-3.5-flash-lite

# 使用本地或实验室 vLLM
python benchmark.py --api_base http://127.0.0.1:8000/v1 --api_key EMPTY --model roboagent
```

---

## 目录结构

```text
harness-lab/
├── harness_core.py       # 核心引擎：Naive vs Structured 双策略、护栏与退避重试
├── sandbox_tools.py      # 隔离沙箱与 ACI 工具层（行号读取、精准编辑、超时与输出截断）
├── eval_suite.py         # 10 道真实 Python Bug 修复评测基准题与单元测试
├── benchmark.py          # 批量 A/B 对比跑分脚本，自动输出 Markdown 表格与 JSON 报告
├── benchmark_report.json # gemini-3.5-flash-lite 10 题实测报告原件
├── server.py             # 零依赖本地可视化 Web 服务器
└── index.html            # 浏览器单步轨迹与沙箱代码快照可视化面板
```
