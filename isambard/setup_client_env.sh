#!/bin/bash
# One-off setup of the environment the experiment scripts need on Isambard (aarch64):
#   SWI-Prolog 10.0.2 built from source into ~/prolog_llm/swipl  (conda-forge has no aarch64 build)
#   a Python venv ~/prolog_llm/client_env with openai, python-dotenv and pyswip 0.3.3
# Run on a login node, in the background (takes ~15-25 minutes with one CPU):
#   nohup bash ~/prolog_llm/kinship-llm-prolog/isambard/setup_client_env.sh > ~/prolog_llm/setup_client_env.log 2>&1 &
# It ends with "SETUP OK" when everything works.

set -euo pipefail
SWI_VERSION=10.0.2
BASE="$HOME/prolog_llm"
PREFIX="$BASE/swipl"
ENV="$BASE/client_env"
BUILD="$BASE/build_swipl"
export PATH="$HOME/.local/bin:$PATH"          # uv

echo "[$(date)] 1/4 Python environment"
[ -d "$ENV" ] || uv venv "$ENV" --python 3.12
source "$ENV/bin/activate"
uv pip install openai python-dotenv "pyswip==0.3.3" cmake ninja

echo "[$(date)] 2/4 SWI-Prolog $SWI_VERSION source"
mkdir -p "$BUILD" && cd "$BUILD"
TARBALL="swipl-$SWI_VERSION.tar.gz"
if ! tar tzf "$TARBALL" >/dev/null 2>&1; then           # missing or incomplete
  rm -f "$TARBALL"
  curl -fL --retry 3 -o "$TARBALL" "https://www.swi-prolog.org/download/stable/src/$TARBALL" \
  || { rm -f "$TARBALL"; echo "swi-prolog.org failed; using the GitHub release archive";
       curl -fL --retry 3 -o "$TARBALL" "https://github.com/SWI-Prolog/swipl/archive/refs/tags/V$SWI_VERSION.tar.gz"; }
fi
rm -rf "swipl-$SWI_VERSION" && tar xzf "swipl-$SWI_VERSION.tar.gz"

echo "[$(date)] 3/4 build (core only: the experiments use built-in predicates)"
cd "swipl-$SWI_VERSION" && mkdir -p build && cd build
cmake -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX="$PREFIX" \
      -DSWIPL_PACKAGES=OFF -DUSE_GMP=OFF -DINSTALL_DOCUMENTATION=OFF -DBUILD_TESTING=OFF ..
ninja -j 2
ninja install

echo "[$(date)] 4/4 test"
export PATH="$PREFIX/bin:$PATH"
swipl --version
TMP=$(mktemp -d)
printf "p(a).\np(b).\np(b).\n" > "$TMP/t.pl"
OUT=$(python "$BASE/kinship-llm-prolog/prolog_worker.py" "$TMP/t.pl" "p(Who)" --count)
echo "worker: $OUT"
echo "$OUT" | grep -q '"count": 2' && echo "SETUP OK" || { echo "SETUP FAILED: worker output unexpected"; exit 1; }
