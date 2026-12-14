#!/usr/bin/env bash
# One-command boot: llama-server (if needed) + Open-LLM-VTuber (Mei)
set -euo pipefail
cd "$(dirname "$0")"

# --- 1. Start llama-server if not already listening on 8080 ---
if ! curl -sf http://127.0.0.1:8080/health >/dev/null 2>&1; then
    echo "[start] llama-server not up — launching on :8080 ..."
    nohup llama-server \
        -hf unsloth/Qwen4-35B-A3B-GGUF:UD-Q3_K_XL \
        --load-mode mmap --lazy-mode on -ot per_layer_token_embd=CPU \
        --host 127.0.0.1 --port 8080 --alias qwen4-35b-a3b \
        --ctx-size 32768 --temp 1.0 --top-p 0.95 --top-k 20 --min-p 0 \
        > llama-server.log 2>&1 &
    echo "[start] waiting for llama-server to become healthy ..."
    for i in $(seq 1 120); do
        if curl -sf http://127.0.0.1:8080/health >/dev/null 2>&1; then
            echo "[start] llama-server healthy."
            break
        fi
        sleep 2
        if [ "$i" -eq 120 ]; then
            echo "[start] ERROR: llama-server did not come up in 240s. See llama-server.log" >&2
            exit 1
        fi
    done
else
    echo "[start] llama-server already running on :8080"
fi

# --- 2. Start Open-LLM-VTuber ---
echo "[start] starting Open-LLM-VTuber ..."
export PATH="$HOME/.local/bin:$PATH"
exec .venv/bin/python run_server.py