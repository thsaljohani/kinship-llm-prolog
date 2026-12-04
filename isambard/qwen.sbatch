#!/bin/bash
#SBATCH --job-name=kin-qwen
#SBATCH --partition=workq
#SBATCH --nodes=1
#SBATCH --gpus=4
#SBATCH --exclusive
#SBATCH --time=23:59:00
#SBATCH --output=logs/%x-%j.out
#
# Qwen2.5-72B-Instruct served by vLLM on one node (4 GPUs), then A0-A3 on Eskimo and A3 on Crow.
# Submit from the repository folder:
#   sbatch isambard/qwen.sbatch run1
#   sbatch --dependency=afterok:<run1 job id> isambard/qwen.sbatch run2
#   sbatch --dependency=afterok:<run1 job id> isambard/qwen.sbatch run3
# run2 and run3 reuse the libraries that Qwen generated in run1.

set -eo pipefail
RUN_ID="${1:?usage: sbatch isambard/qwen.sbatch run1|run2|run3}"
TAG=qwen
SERVED=qwen2.5-72b-instruct
MODEL_DIR="${MODEL_DIR:?set MODEL_DIR to the folder with Qwen2.5-72B-Instruct (config.json + 37 .safetensors)}"   # folder with config.json and the 37 .safetensors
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

# 127.0.0.1: the server is reachable only from this node.
# --generation-config vllm: ignore the sampling defaults in the model's generation_config.json
# (Qwen ships temperature 0.7, top_p 0.8, repetition_penalty 1.05); requests set temperature 0.
vllm serve "$MODEL_DIR" --served-model-name "$SERVED" \
  --host 127.0.0.1 --port 8000 \
  --tensor-parallel-size 4 --max-model-len 16384 \
  --generation-config vllm --seed 0 \
  > "logs/vllm-${TAG}-${RUN_ID}-${SLURM_JOB_ID}.log" 2>&1 &
VLLM_PID=$!
deactivate

VLLM_PID=$VLLM_PID bash isambard/run_clients.sh "$TAG" "$RUN_ID" "$SERVED" && STATUS=0 || STATUS=$?
kill "$VLLM_PID" 2>/dev/null || true
exit $STATUS
