# Harness-Lab × My-Agent：开源小模型 + Harness 工程打平闭源模型全栈评测平台

一个零第三方依赖、带 **30 道真实工程 Bug 基准题**、**SSE 实时流式调试台**、**多模型矩阵对比看板（Pass@1 / Token / P95 延迟 / tokens/s）**、**SHA256 考卷防篡改护栏** 以及 **双卡 RTX 4090 vLLM (TP=2) + Docker Compose 一键启动** 的全栈 Coding Agent Harness 工程项目。

---

## 核心特性

1. **30 题工程级 Python 修复基准（`eval_suite.py` + `eval_suite_ext.py`）**：覆盖算法/数据结构、协议解析、状态机熔断器、限流与 TTL 缓存、RAG 分块、数值稳定 Softmax、PID 抗饱和、路径穿越安全校验等 30 道真实工程题，每题配备独立 `unittest` 自动裁判。
2. **五重确定性安全护栏（`sandbox_tools.py` + `harness_core.py`）**：
   - 独立隔离沙箱 + 路径穿越拦截（防前缀绕过）
   - 禁改 `test_*.py` 考卷护栏 + **SHA256 考卷完整性防篡改校验**
   - 8s 命令超时强杀 + 2000 字符头尾保留截断
   - JSON 格式异常自动纠偏 + 连续重复调用死循环检测
   - 429/500/502/503/504 指数退避重试
3. **多模型 × 多策略矩阵评测（`matrix_benchmark.py`）**：一键对照 `Base + Naive` vs `Base + Structured` vs `LoRA + Structured` vs `Cloud API`，自动量化 **Pass@1、平均步数、均耗 Token、P95 单步延迟、吞吐（tokens/s）**。
4. **全栈可视化调试台 + Docker Compose 一键启动**：
   - **SSE 实时流式轨迹回放**：每一步 Thought / Tool Call / Observation / 代码快照实时推送；
   - **多模型对比看板**：可视化柱状图展示不同模型与 Harness 策略指标；
   - **双卡 RTX 4090 `vLLM (TP=2)` 部署脚本**：支持 `Qwen2.5-Coder-14B / 32B-AWQ` 以及动态挂载 `my-agent` LoRA 适配器零重启对照。

---

## 阶段实测基线（`gemini-3.5-flash-lite` 10 题 A/B）

| Harness 策略 | Pass@1 | 通过题数 | 平均步数 | 格式异常 / 护栏纠偏 |
| :--- | :---: | :---: | :---: | :---: |
| **`naive`（基线组）** | **10.0%** | 1 / 10 | 3.7 | 7 次解析异常直接失败 |
| **`structured`（改进组）** | **90.0%** | **9 / 10** | 6.8 | **10 次格式异常全部拉回** |

---

## 快速开始

### 方式 1：Docker Compose 一键启动
```bash
# 启动全栈可视化调试台与多模型看板 (http://127.0.0.1:8765)
docker compose up -d

# 在双卡 RTX 4090 服务器上同时拉起 vLLM (TP=2) + 前端
docker compose --profile gpu up -d
```

### 方式 2：本地直接启动（零第三方依赖）
```bash
python server.py
# 打开 http://127.0.0.1:8765
```

### 方式 3：在双卡 4090 上一键跑 30 题多模型对照矩阵
```bash
# 1. 双卡启动 vLLM (TP=2)，可选同时挂载 LoRA
bash serve_vllm_tp2.sh Qwen/Qwen2.5-Coder-14B-Instruct 8000

# 2. 运行 30 题多策略矩阵评测（结果自动同步到 Web 看板）
python matrix_benchmark.py --limit 30 --runs \
  "Coder-14B+Naive|http://127.0.0.1:8000/v1|EMPTY|Qwen/Qwen2.5-Coder-14B-Instruct|naive" \
  "Coder-14B+Structured|http://127.0.0.1:8000/v1|EMPTY|Qwen/Qwen2.5-Coder-14B-Instruct|structured"
```
