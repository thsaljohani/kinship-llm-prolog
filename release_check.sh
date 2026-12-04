#!/bin/bash
# Checks before every push. Run from the repository folder, after "git add":
#   bash release_check.sh
# Looks only at what git will publish (tracked + staged files, and the whole history).
# Exit code = number of FAILs.

cd "$(dirname "$0")" || exit 1
git rev-parse --git-dir >/dev/null 2>&1 || { echo "FAIL  not a git repository"; exit 1; }
FAILS=0
pass() { echo "PASS  $*"; }
fail() { echo "FAIL  $*"; FAILS=$((FAILS+1)); }

KEYS='sk-[A-Za-z0-9_-]{16,}|sk-proj-|sk-ant-|hf_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{20,}|github_pat_|xox[bp]-'
PERSONAL='thsaljohani|u6xz|/Users/[A-Za-z]|tha\.johani'

echo "== 1. secrets in the files to be published"
hits=$(git grep --cached -IlE "$KEYS" -- . ':!release_check.sh' 2>/dev/null)
[ -z "$hits" ] && pass "no API-key patterns" || fail "API-key pattern in: $hits"
hits=$(git grep --cached -IlE '^(OPENAI|DEEPSEEK|ANTHROPIC|HF)_[A-Z_]*KEY=.+' -- . 2>/dev/null)
[ -z "$hits" ] && pass "no KEY=value lines" || fail "KEY=value in: $hits"

echo "== 2. secrets in the git history"
if git rev-parse HEAD >/dev/null 2>&1; then
  hits=$(git log --all -p -- . ':!release_check.sh' | grep -aEc "$KEYS")
  [ "$hits" = "0" ] && pass "history clean" || fail "$hits key-like line(s) in history: rewrite history before pushing"
else
  echo "INFO  no commits yet"
fi

echo "== 3. files that must not be published"
bad=$(git ls-files --cached | grep -E '(^|/)\.env$|(^|/)\.env\.[^e]|\.zip$|(^|/)logs/|\.DS_Store|__MACOSX|preflight\.txt|_progress\.json$|qwen_libs/')
[ -z "$bad" ] && pass "no .env, zips, logs, progress files" || fail "tracked: $bad"

echo "== 4. personal paths and names"
hits=$(git grep --cached -IlE "$PERSONAL" -- . ':!release_check.sh' 2>/dev/null)
[ -z "$hits" ] && pass "none" || fail "found in: $hits"

echo "== 5. file versions (sha256, first 12 characters)"
check() { h=$(git show ":$1" 2>/dev/null | shasum -a 256 | cut -c1-12)
          [ "$h" = "$2" ] && pass "$2  $1" || fail "$1 is ${h:-missing}, expected $2"; }
check A0_llm_only.py      b4a3f1c4a623
check A1_llm_queries.py   2cd8ed557b50
check A2_deterministic.py 459b03de56dc
check A3_windsor.py       fa5fd4376440
check prolog_worker.py    be848be78012
check data/eskimo.jsonl   c869a2b4a0ae
check data/crow.jsonl     40faca4c5e4c
check questions_80/eskimo_80.jsonl 204de9f341d0
check questions_80/crow_80.jsonl   378717df1257

echo "== 6. size"
echo "INFO  $(git ls-files --cached | wc -l | tr -d ' ') files, $(git ls-files --cached -z | xargs -0 cat | wc -c | awk '{printf "%.1f MB", $1/1e6}')"
big=$(git ls-files --cached -z | xargs -0 ls -l | awk '$5 > 50*1024*1024 {print $9}')
[ -z "$big" ] && pass "no file over 50 MB" || fail "over 50 MB: $big"

echo "== 7. README finished"
n=$(git show :README.md 2>/dev/null | grep -c 'TODO')
[ "$n" = "0" ] && pass "no TODO left" || fail "$n TODO line(s) left in README.md"

echo; [ $FAILS -eq 0 ] && echo "RELEASE CHECK: all passed" || echo "RELEASE CHECK: $FAILS FAIL(s)"
exit $FAILS
