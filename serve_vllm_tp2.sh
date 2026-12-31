#!/usr/bin/env bash
set -euo pipefail

# ============================================================
# 双卡 RTX 4090 (2 x 24GB = 48GB) vLLM TP=2 一键部署脚本
# 支持同时挂载 Base 模型与你的 LoRA 适配器（动态切换 A/B 对照零重启！）
#
# 推荐模型选择：
#   1. Qwen/Qwen2.5-Coder-14B-Instruct      (BF16 双卡 TP=2，速度极快，约占 28GB)
#   2. Qwen/Qwen2.5-Coder-32B-Instruct-AWQ  (4-bit AWQ 双卡 TP=2，最强开源代码底座，约占 22GB)
#   3. Qwen/Qwen2.5-7B-Instruct + LoRA      (挂载 my-agent 微调出的 LoRA 适配器对照)
#
# 用法示例：
#   bash serve_vllm_tp2.sh Qwen/Qwen2.5-Coder-14B-Instruct 8000
#   bash serve_vllm_tp2.sh Qwen/Qwen2.5-7B-Instruct 8000 roboagent-lora=../outputs/qwen2.5-7b-agent-lora
# ============================================================

MODEL="${1:-Qwen/Qwen2.5-Coder-14B-Instruct}"
PORT="${2:-8000}"
LORA_SPEC="${3:-}"

export CUDA_VISIBLE_DEVICES="${CUDA_VISIBLE_DEVICES:-0,1}"
export HF_ENDPOINT="${HF_ENDPOINT:-https://hf-mirror.com}"

CMD=(
    vllm serve "${MODEL}"
    --host 0.0.0.0
    --port "${PORT}"
    --tensor-parallel-size 2
    --gpu-memory-utilization 0.88
    --max-model-len 8192
    --enable-auto-tool-choice
    --tool-call-parser hermes
)

if [ -n "${LORA_SPEC}" ]; then
    echo "启用动态 LoRA 挂载: ${LORA_SPEC}"
    CMD+=(--enable-lora --lora-modules "${LORA_SPEC}")
fi

echo "=========================================="
echo " 启动双卡 RTX 4090 vLLM (TP=2) 推理服务"
echo " 模型: ${MODEL}"
echo " 地址: http://0.0.0.0:${PORT}/v1"
echo "=========================================="

exec "${CMD[@]}"
