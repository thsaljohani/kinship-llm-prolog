#!/bin/bash
#SBATCH --job-name=kin-dsv25
#SBATCH --partition=workq
#SBATCH --nodes=1
#SBATCH --gpus=4
#SBATCH --exclusive
#SBATCH --time=23:59:00
#SBATCH --output=logs/%x-%j.out
#
# DeepSeek-V2.5-1210 (236B MoE, BF16 weights ~470 GB) served by vLLM on ONE node (4 GH200), then
# A0-A3 on Eskimo and A3 on Crow (isambard/run_clients.sh). No Ray.
# The BF16 weights (~110 GiB per GPU at tensor parallel 4) do not fit in the ~95 GiB of each GPU, so
# CPU_OFFLOAD_GB GiB per GPU are kept in the Grace CPU memory (fast NVLink-C2C on GH200).
# Submit from the repository folder:
#   sbatch isambard/deepseek25.sbatch run1
#   sbatch isambard/deepseek25.sbatch run2      (after run1 has finished: reuses run1's libraries)
#   sbatch isambard/deepseek25.sbatch run3
#   only some architectures: sbatch --export=ALL,ARCHS="A3_crow" isambard/deepseek25.sbatch run1
#   more offload if vLLM reports CUDA out of memory: sbatch --export=ALL,CPU_OFFLOAD_GB=60 ...

set -eo pipefail
RUN_ID="${1:?usage: sbatch isambard/deepseek25.sbatch run1|run2|run3}"
TAG=dsv25
SERVED=deepseek-v2.5-1210
MODEL_DIR="${MODEL_DIR:?set MODEL_DIR to the folder with DeepSeek-V2.5-1210}"
CPU_OFFLOAD_GB="${CPU_OFFLOAD_GB:-40}"
VLLM_ENV="$HOME/prolog_llm/vllm/.venv"

cd "$SLURM_SUBMIT_DIR"
mkdir -p logs
[ -f "$MODEL_DIR/config.json" ] || { echo "No model at $MODEL_DIR (set MODEL_DIR)"; exit 1; }


module reset >/dev/null 2>&1 || true
module load brics/nccl 2>/dev/null || echo "note: brics/nccl not loaded (not needed on one node)"
source "$VLLM_ENV/bin/activate"

# Job-private temp dir, set AFTER "module reset/load": the module system sets TMPDIR to
# /local/user/<uid>, which may not exist on the compute node; torch then fails at import
# (jobs 8212496, 8215490, 8215640, 8215942).
export TMPDIR="/tmp/${USER}-${SLURM_JOB_ID}"
export TEMP="$TMPDIR" TMP="$TMPDIR"
mkdir -p "$TMPDIR"
# Job-private compile caches too: a cache kept in ~/.cache/vllm from an earlier job points to that
# job's temp folder, which no longer exists (Qwen job 8225190: Permission denied in torch's
# autotune cache). Each job compiles afresh (a few minutes).
export VLLM_CACHE_ROOT="$TMPDIR/vllm_cache" TORCHINDUCTOR_CACHE_DIR="$TMPDIR/inductor" TRITON_CACHE_DIR="$TMPDIR/triton"
mkdir -p "$VLLM_CACHE_ROOT" "$TORCHINDUCTOR_CACHE_DIR" "$TRITON_CACHE_DIR"
echo "TMPDIR=$TMPDIR"
python -c "import tempfile; print('python tempdir:', tempfile.gettempdir())"
export HF_HUB_OFFLINE=1

# --generation-config vllm: ignore the sampling defaults in the model's generation_config.json.
# --max-model-len 8192: our prompts are well under this; it keeps the KV cache small.
vllm serve "$MODEL_DIR" --served-model-name "$SERVED" \
  --host 127.0.0.1 --port 8000 \
  --tensor-parallel-size 4 --max-model-len 8192 \
  --cpu-offload-gb "$CPU_OFFLOAD_GB" --gpu-memory-utilization 0.92 \
  --generation-config vllm --seed 0 \
  > "logs/vllm-${TAG}-${RUN_ID}-${SLURM_JOB_ID}.log" 2>&1 &
VLLM_PID=$!
deactivate

# loading ~470 GB of weights can take a while
VLLM_PID=$VLLM_PID WAIT_MIN=120 bash isambard/run_clients.sh "$TAG" "$RUN_ID" "$SERVED" && STATUS=0 || STATUS=$?
kill "$VLLM_PID" 2>/dev/null || true
exit $STATUS
