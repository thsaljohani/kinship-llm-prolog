#!/bin/bash
# GPT-4o through the OpenAI API (run on your own computer, not on Isambard).
# Needs OPENAI_API_KEY and OPENAI_MODEL (a dated snapshot, e.g. gpt-4o-2024-08-06) in the
# terminal environment; a .env file is optional.
# Usage, from this folder:
#   bash run_gpt4o.sh run1
#   bash run_gpt4o.sh run2      # after run1 has finished (reuses run1's libraries)
#   bash run_gpt4o.sh run3
# Writes to results/<arch>_gpt4o_<run>/ and prolog_files/<arch>_gpt4o_<run>/, logs in logs/.

set -o pipefail
RUN_ID="${1:?usage: bash run_gpt4o.sh run1|run2|run3}"
TAG=gpt4o
export RUN="${TAG}_${RUN_ID}"
cd "$(dirname "$0")"
# key and model come from the terminal environment (or from .env, if you keep one)
[ -n "$OPENAI_API_KEY" ] || grep -q '^OPENAI_API_KEY=.\+' .env 2>/dev/null \
  || { echo "OPENAI_API_KEY is not set in this terminal"; exit 1; }
[ -n "$OPENAI_MODEL" ] || grep -q '^OPENAI_MODEL=.\+' .env 2>/dev/null \
  || { echo "set a dated model first, e.g.: export OPENAI_MODEL=gpt-4o-2024-08-06"; exit 1; }
unset OPENAI_BASE_URL

# run2/run3 reuse the libraries GPT-4o generated in run1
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
python3 A0_llm_only.py eskimo      > "logs/A0_${RUN}.log"      2>&1 &
python3 A1_llm_queries.py eskimo   > "logs/A1_${RUN}.log"      2>&1 &
python3 A2_deterministic.py eskimo > "logs/A2_${RUN}.log"      2>&1 &
python3 A3_windsor.py eskimo       > "logs/A3_${RUN}.log"      2>&1 &
python3 A3_windsor.py crow         > "logs/A3_crow_${RUN}.log" 2>&1 &
echo "running $RUN (5 scripts in parallel); follow with: tail -f logs/*_${RUN}.log"

FAIL=0
for job in $(jobs -p); do wait "$job" || FAIL=1; done
echo "finished $RUN (failures: $FAIL)"
tail -n 3 logs/A*_"${RUN}".log
exit $FAIL