"""
A0: bare LLM — GPT-4o answers each question directly from the text (no Prolog).
Evaluates GPT-4o directly answering kinship questions.
Matches exactly the same prompt as the Llama version for fair comparison.
"""

import os
import json
import glob
from openai import OpenAI
from collections import defaultdict
from dotenv import load_dotenv

load_dotenv()
client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))

RUN = os.environ.get("RUN", "")  # e.g. RUN=run1 writes to new folders and never reuses cached outputs
SUFFIX = f"_{RUN}" if RUN else ""
RESULTS_DIR = f"results/A0{SUFFIX}"
os.makedirs(RESULTS_DIR, exist_ok=True)
MODEL = os.environ.get("OPENAI_MODEL", "gpt-4o")  # pin a dated snapshot in .env for the rerun
DATA_DIR = "data"


# ── LLM inference ─────────────────────────────────────────────────────────────
def _log_api(resp):
    """Append the model version, fingerprint and finish reason of every API call to the run's log."""
    import json as _json, time as _time
    choice = resp.choices[0]
    usage = getattr(resp, "usage", None)
    entry = {"time": _time.strftime("%Y-%m-%dT%H:%M:%SZ", _time.gmtime()), "requested_model": MODEL,
             "model": getattr(resp, "model", None), "system_fingerprint": getattr(resp, "system_fingerprint", None),
             "finish_reason": getattr(choice, "finish_reason", None),
             "prompt_tokens": getattr(usage, "prompt_tokens", None), "completion_tokens": getattr(usage, "completion_tokens", None)}
    with open(os.path.join(RESULTS_DIR, "api_log.jsonl"), "a") as f:
        f.write(_json.dumps(entry) + "\n")


def llm_generate(prompt):
    resp = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=64,
        temperature=0
    )
    _log_api(resp)
    return resp.choices[0].message.content.strip()


# ── Evaluate ──────────────────────────────────────────────────────────────────
def evaluate(predicted_str, ground_truth):
    predicted = str(predicted_str).strip().lower()
    if isinstance(ground_truth, list):
        gt_set = set(str(g).strip().lower() for g in ground_truth)
        pred_set = set(p.strip() for p in predicted.split(","))
        return pred_set == gt_set
    else:
        return predicted == str(ground_truth).strip().lower()


# ── Run one context style ─────────────────────────────────────────────────────
def run_context(questions, context_key):
    results = []
    for i, q in enumerate(questions):
        try:
            context = q[context_key]
            question = q["question_text"]
            ground_truth = q["ground_truth"]

            prompt = (
                f"Answer the following question using ONLY the information provided below. "
                f"Return ONLY the answer as a name or comma-separated names. No explanation.\n\n"
                f"Context: {context}\n\n"
                f"Question: {question}\n"
                f"Answer:"
            )

            predicted = llm_generate(prompt)
            correct = evaluate(predicted, ground_truth)

            results.append({
                "question_id":  q["question_id"],
                "n_hops":       q["n_hops"],
                "context_type": context_key,
                "question":     question,
                "ground_truth": ground_truth,
                "predicted":    predicted,
                "correct":      correct
            })

        except Exception as e:
            print(f"    ERROR on question {i}: {e}")
            results.append({
                "question_id":  q.get("question_id", i),
                "n_hops":       q.get("n_hops", 0),
                "context_type": context_key,
                "question":     q.get("question_text", ""),
                "ground_truth": q.get("ground_truth", ""),
                "predicted":    "",
                "correct":      False,
                "error":        str(e)
            })

    return results


# ── Accuracy helpers ──────────────────────────────────────────────────────────
def accuracy(results):
    correct = sum(r["correct"] for r in results)
    return round(correct / len(results) * 100, 2) if results else 0

def accuracy_per_hop(results):
    hop_scores = defaultdict(lambda: {"correct": 0, "total": 0})
    for r in results:
        hop_scores[r["n_hops"]]["total"] += 1
        if r["correct"]:
            hop_scores[r["n_hops"]]["correct"] += 1
    return {
        h: round(v["correct"] / v["total"] * 100, 2)
        for h, v in hop_scores.items()
    }


# ── Run one system ────────────────────────────────────────────────────────────
def run_system(jsonl_path):
    system_name = os.path.basename(jsonl_path).replace(".jsonl", "")
    out_path = f"{RESULTS_DIR}/{system_name}.json"

    if os.path.exists(out_path):
        print(f"    {system_name} already done — skipping")
        return

    with open(jsonl_path) as f:
        questions = [json.loads(line) for line in f]

    print(f"   {system_name}: {len(questions)} questions")

    all_results = {}
    for ctx in ["context_template", "context_narrative", "context_distractor"]:
        print(f"    Running {ctx}...")
        results = run_context(questions, ctx)
        all_results[ctx] = {
            "accuracy":    accuracy(results),
            "hop_acc":     accuracy_per_hop(results),
            "details":     results
        }
        print(f"     {ctx}: {all_results[ctx]['accuracy']}%")

    output = {
        "system":      system_name,
        "condition":   "A0 — bare LLM",
        "model":       "GPT-4o",
        "n_questions": len(questions),
        "results":     all_results
    }

    with open(out_path, "w") as f:
        json.dump(output, f, indent=2)

    print(f"   {system_name} done | "
          f"template: {all_results['context_template']['accuracy']}% | "
          f"narrative: {all_results['context_narrative']['accuracy']}% | "
          f"distractor: {all_results['context_distractor']['accuracy']}%")


# ── Main ──────────────────────────────────────────────────────────────────────
import sys
# optional system name (e.g. "eskimo"), as in the other scripts; without it, every file in data/
only = sys.argv[1] if len(sys.argv) > 1 else None
jsonl_files = [f"{DATA_DIR}/{only}.jsonl"] if only else sorted(glob.glob(f"{DATA_DIR}/*.jsonl"))
jsonl_files = [f for f in jsonl_files if os.path.exists(f)]

if not jsonl_files:
    print(f"No .jsonl files found in '{DATA_DIR}/'")
else:
    print(f"A0 — bare LLM | model={MODEL}\n" + "="*50)
    print(f"Found {len(jsonl_files)} systems: {[os.path.basename(f) for f in jsonl_files]}\n")
    for fpath in jsonl_files:
        system = os.path.basename(fpath).replace(".jsonl", "")
        print(f"\nSystem: {system.upper()}")
        run_system(fpath)
    print(f"\nDone — results saved in {RESULTS_DIR}/")
