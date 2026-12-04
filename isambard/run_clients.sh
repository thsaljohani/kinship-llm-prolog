#!/bin/bash
# Runs the experiment scripts against the vLLM server on this node.
# Usage: bash isambard/run_clients.sh TAG RUN_ID SERVED_MODEL_NAME   (called by the .sbatch files)
# Writes to results/<arch>_<TAG>_<RUN_ID>/ and prolog_files/<arch>_<TAG>_<RUN_ID>/.

set -o pipefail
TAG="$1"; RUN_ID="$2"; SERVED="$3"
export RUN="${TAG}_${RUN_ID}"

# environment made by isambard/setup_client_env.sh: Python venv + SWI-Prolog built from source
source "${CLIENT_ENV:-$HOME/prolog_llm/client_env}/bin/activate"
export PATH="${SWIPL_PREFIX:-$HOME/prolog_llm/swipl}/bin:$PATH"
command -v swipl >/dev/null || { echo "swipl not found: run isambard/setup_client_env.sh first"; exit 1; }

export OPENAI_BASE_URL="http://127.0.0.1:8000/v1"
export OPENAI_API_KEY=EMPTY
export OPENAI_MODEL="$SERVED"
export NO_PROXY="127.0.0.1,localhost" no_proxy="127.0.0.1,localhost"

WAIT_MIN="${WAIT_MIN:-60}"                     # minutes to wait for the weights to load
echo "[$(date)] waiting up to $WAIT_MIN min for vLLM ($SERVED)..."
for i in $(seq 1 $((WAIT_MIN * 6))); do
  curl -sf "$OPENAI_BASE_URL/models" >/dev/null && break
  if [ -n "$VLLM_PID" ] && ! kill -0 "$VLLM_PID" 2>/dev/null; then
    echo "vLLM process exited before it was ready; see logs/vllm-*.log"; exit 1
  fi
  sleep 10
done
curl -sf "$OPENAI_BASE_URL/models" >/dev/null || { echo "vLLM did not start; see logs/vllm-*.log"; exit 1; }
echo "[$(date)] server ready"

# run2/run3 reuse the libraries the same model generated in run1
if [ "$RUN_ID" != "run1" ]; then
  for pair in A2:_rule_library.pl A3:_windsor_library.pl A3:_windsor_english.txt \
              A3_crow:_windsor_library.pl A3_crow:_windsor_english.txt; do
    arch="${pair%%:*}"; f="${pair#*:}"
    src="prolog_files/${arch}_${TAG}_run1/$f"
    [ -f "$src" ] || { echo "missing $src: run1 must finish first"; exit 1; }
    mkdir -p "prolog_files/${arch}_${RUN}"
    cp -n "$src" "prolog_files/${arch}_${RUN}/"
  done
fi

mkdir -p logs
# ARCHS selects what to run (default: everything), e.g. ARCHS="A3 A3_crow" to re-run A3 only.
# LIMIT=N runs only the first N questions (A2, A3, A3_crow; they resume later from where they stopped).
ARCHS="${ARCHS:-A0 A1 A2 A3 A3_crow}"
if [ -n "$LIMIT" ]; then
  for a in $ARCHS; do case "$a" in A0|A1) echo "LIMIT is not supported by $a; use ARCHS without A0/A1"; exit 1;; esac; done
fi
echo "[$(date)] running: $ARCHS ${LIMIT:+(first $LIMIT questions)}"
for a in $ARCHS; do
  case "$a" in
    A0)      python3 A0_llm_only.py eskimo      > "logs/A0_${RUN}.log"      2>&1 & ;;
    A1)      python3 A1_llm_queries.py eskimo   > "logs/A1_${RUN}.log"      2>&1 & ;;
    A2)      python3 A2_deterministic.py eskimo $LIMIT > "logs/A2_${RUN}.log"      2>&1 & ;;
    A3)      python3 A3_windsor.py eskimo $LIMIT > "logs/A3_${RUN}.log"      2>&1 & ;;
    A3_crow) python3 A3_windsor.py crow $LIMIT   > "logs/A3_crow_${RUN}.log" 2>&1 & ;;
    *) echo "unknown architecture in ARCHS: $a"; exit 1 ;;
  esac
done

FAIL=0
for job in $(jobs -p); do wait "$job" || FAIL=1; done
echo "[$(date)] finished $RUN (failures: $FAIL)"
tail -n 3 logs/A*_"${RUN}".log
exit $FAIL
