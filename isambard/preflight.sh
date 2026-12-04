#!/bin/bash
# Read-only checks before submitting GPU jobs. Runs on a LOGIN node, uses no GPU, changes nothing
# (except a temporary folder under /tmp that it deletes).
#   bash ~/prolog_llm/kinship-llm-prolog/isambard/preflight.sh
# Every check prints PASS, FAIL or INFO; the summary at the end counts the FAILs.

REPO="$HOME/prolog_llm/kinship-llm-prolog"
MODELS="${MODELS:?set MODELS to the folder that holds the model folders}"
VLLM_ENV="$HOME/prolog_llm/vllm/.venv"
CLIENT_ENV="$HOME/prolog_llm/client_env"
SWIPL_BIN="$HOME/prolog_llm/swipl/bin"
FAILS=0
pass() { echo "PASS  $*"; }
fail() { echo "FAIL  $*"; FAILS=$((FAILS+1)); }
info() { echo "INFO  $*"; }
cd "$REPO" || { echo "FAIL  no repo at $REPO"; exit 1; }

echo "== 1. files (sha256, first 12 characters)"
for f in A0_llm_only.py A1_llm_queries.py A2_deterministic.py A3_windsor.py prolog_worker.py \
         data/eskimo.jsonl data/crow.jsonl isambard/qwen.sbatch isambard/deepseek25.sbatch \
         isambard/run_clients.sh; do
  [ -f "$f" ] && info "$(sha256sum "$f" | cut -c1-12)  $f" || fail "missing $f"
done
for f in isambard/*.sh isambard/*.sbatch; do bash -n "$f" 2>/dev/null || fail "bash syntax error in $f"; done
pass "bash syntax of isambard/*.sh and *.sbatch checked"

echo "== 2. data"
source "$CLIENT_ENV/bin/activate" 2>/dev/null || fail "cannot activate $CLIENT_ENV"
python - <<'EOF'
import json
e=[json.loads(l) for l in open("data/eskimo.jsonl")]; c=[json.loads(l) for l in open("data/crow.jsonl")]
g=[q["ground_truth"] for q in e if q["question_id"]=="eskimo_0244"]
print(("PASS" if len(e)==100 else "FAIL")+f"  eskimo.jsonl: {len(e)} questions")
print(("PASS" if len(c)==100 else "FAIL")+f"  crow.jsonl: {len(c)} questions")
print(("PASS" if g==[["Melissa Jones"]] else "FAIL")+f"  eskimo_0244 gold = {g}")
EOF

echo "== 3. client environment (Python + SWI-Prolog)"
export PATH="$SWIPL_BIN:$PATH"
command -v swipl >/dev/null && pass "swipl: $(swipl --version 2>&1)" || fail "swipl not found in $SWIPL_BIN"
python -c "import openai, dotenv, pyswip; print('PASS  python packages: openai', openai.__version__, '| pyswip', pyswip.__version__ if hasattr(pyswip,'__version__') else 'ok')" 2>&1 | sed 's/^Traceback/FAIL  Traceback/'
T=$(mktemp -d /tmp/preflight-XXXX)
printf "p(a).\np(b).\np(b).\n" > "$T/t.pl"
OUT=$(python prolog_worker.py "$T/t.pl" "p(Who)" --count 2>&1)
echo "$OUT" | grep -q '"count": 2' && pass "prolog_worker: $OUT" || fail "prolog_worker: $OUT"
for s in A0_llm_only A1_llm_queries A2_deterministic A3_windsor prolog_worker; do
  python -m py_compile "$s.py" 2>/dev/null && : || fail "python syntax error in $s.py"
done
pass "python syntax of the five scripts checked"
python - <<'EOF'
import re
s=open("A3_windsor.py").read()
ok = "as understood in the Crow kinship system" in s and "def sanitize_library" in s and "Define both the basic genealogical relations" in s
print(("PASS" if ok else "FAIL")+"  A3_windsor.py has the Crow prompt change and the primitive guard")
EOF
rm -rf "$T"; deactivate 2>/dev/null

echo "== 4. model weights"
for m in Qwen2.5-72B-Instruct DeepSeek-V2.5-1210; do
  d="$MODELS/$m"
  [ -f "$d/config.json" ] || { fail "$m: no config.json in $d"; continue; }
  have=$(ls "$d"/*.safetensors 2>/dev/null | wc -l)
  want=$(python3 -c "import json;print(len(set(json.load(open('$d/model.safetensors.index.json'))['weight_map'].values())))" 2>/dev/null)
  arch=$(python3 -c "import json;print(json.load(open('$d/config.json'))['architectures'][0])" 2>/dev/null)
  [ "$have" = "$want" ] && pass "$m: $have/$want shards, $arch, $(du -sh "$d" | cut -f1)" || fail "$m: $have of $want shards"
done
python3 - <<EOF
import json
idx=json.load(open("$MODELS/DeepSeek-V2.5-1210/model.safetensors.index.json"))
tot=idx.get("metadata",{}).get("total_size",0)/2**30
per=tot/4; gpu=95*0.92; off=40
print(f"INFO  DeepSeek-V2.5 weights {tot:.0f} GiB -> {per:.0f} GiB per GPU (TP 4); usable GPU ~{gpu:.0f} GiB; with 40 GiB offload {per-off:.0f} GiB stay on GPU")
print(("PASS" if per-off < gpu-6 else "FAIL")+f"  DeepSeek-V2.5 fits with 40 GiB offload (leaves {gpu-(per-off):.1f} GiB for KV cache and activations)")
EOF

echo "== 5. vLLM environment (CPU-only checks)"
source "$VLLM_ENV/bin/activate" 2>/dev/null || fail "cannot activate $VLLM_ENV"
python -c "import torch; print('INFO  torch', torch.__version__)" 2>&1 | tail -1
pip_list=$(uv pip list 2>/dev/null || pip list 2>/dev/null)
echo "$pip_list" | grep -iE "^(vllm|torch|torchvision|torchaudio) " | sed 's/^/INFO  /'
echo "$pip_list" | grep -qiE "^torch .*\+cu129" && pass "torch is the CUDA 12.9 build (aarch64 torchvision wheels carry no +cu tag)" || fail "torch is not +cu129"
vllm serve --help=all 2>/dev/null | grep -q -- "--cpu-offload-gb" && pass "vllm serve accepts --cpu-offload-gb" || info "could not confirm --cpu-offload-gb from vllm --help on the login node"
deactivate 2>/dev/null

echo "== 6. TMPDIR inside a job (same order as the .sbatch files)"
OUT=$(env -i HOME="$HOME" USER="$USER" PATH="/usr/bin:/bin" SLURM_JOB_ID=preflight bash -lc '
  module reset >/dev/null 2>&1 || true
  module load brics/nccl 2>/dev/null || true
  echo "after modules TMPDIR=${TMPDIR:-unset}"
  source "'"$VLLM_ENV"'/bin/activate"
  export TMPDIR="/tmp/${USER}-${SLURM_JOB_ID}"; export TEMP="$TMPDIR" TMP="$TMPDIR"; mkdir -p "$TMPDIR"
  python -c "import tempfile; print(\"python tempdir:\", tempfile.gettempdir())"
  rmdir "$TMPDIR" 2>/dev/null' 2>&1)
echo "$OUT" | sed 's/^/INFO  /'
echo "$OUT" | grep -q "python tempdir: /tmp/${USER}-preflight" && pass "python uses the job's /tmp folder after module loading" || fail "python does not use /tmp/${USER}-<job>"
for f in isambard/qwen.sbatch isambard/deepseek25.sbatch; do
  grep -q 'export VLLM_CACHE_ROOT="$TMPDIR/vllm_cache"' "$f" && pass "$f uses a job-private vLLM/torch/Triton cache" || fail "$f still uses the shared ~/.cache/vllm"
done
n=$(grep -rl "/local/user" "$HOME/.cache/vllm" 2>/dev/null | wc -l)
info "files in ~/.cache/vllm that point to /local/user (not used any more by the jobs): $n"

echo "== 7. previous Qwen run1 (kept: A0, A1, A2 and the A3 Eskimo library)"
for a in A0 A1 A2; do
  f="results/${a}_qwen_run1/eskimo.json"
  [ -f "$f" ] && python3 -c "
import json;d=json.load(open('$f'))['results'];n=sum(len(v['details']) for v in d.values());print(('PASS' if n==300 else 'FAIL')+f'  $a qwen run1: {n}/300 answers')" || fail "missing $f"
done
[ -f prolog_files/A2_qwen_run1/_rule_library.pl ] && pass "Qwen A2 library present" || fail "Qwen A2 library missing"
[ -f prolog_files/A3_qwen_run1/_windsor_library.pl ] && pass "Qwen A3 Eskimo library present (kept)" || fail "Qwen A3 Eskimo library missing"
for f in results/*_qwen_run1/api_log.jsonl; do
  python3 -c "
import json;L=[json.loads(l) for l in open('$f')]
print(f'INFO  $f: {len(L)} calls, max prompt {max(x.get(\"prompt_tokens\") or 0 for x in L)} tokens, max completion {max(x.get(\"completion_tokens\") or 0 for x in L)}, truncated {sum(x.get(\"finish_reason\")==\"length\" for x in L)}')"
done
info "GPT-4o for comparison: longest request 2510 tokens (prompt + completion); DeepSeek-V2.5 is served with max-model-len 8192, Qwen with 16384"

echo "== 8. space"
df -h "$MODELS" "$HOME" 2>/dev/null | sed 's/^/INFO  /'

echo
[ "$FAILS" -eq 0 ] && echo "PREFLIGHT: all checks passed" || echo "PREFLIGHT: $FAILS check(s) FAILED"
