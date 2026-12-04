"""Recompute the tables of the paper from the stored outputs in results/.

    python3 score.py

Gold answers are read from the question files, not from the result files: a stored answer is
re-scored when its gold answer differs from the one in the question file (crow_0282; the
script prints how many answer/context pairs were re-scored). Re-scoring uses the same
comparison as the experiment scripts.

Recall = correct / questions. Precision = correct / answered. Each cell is the mean over
run1-run3 +- standard error; totals pool the three contexts.

Question sets:
  eskimo 100  data/eskimo.jsonl                (Table 2: A0-A3, three models)
  eskimo 80   questions_80/eskimo_80.jsonl     (A3 Eskimo-Crow comparison)
  crow 80     questions_80/crow_80.jsonl       (A3 Eskimo-Crow comparison)
"""
import json
import os
import statistics as st

ROOT = os.path.dirname(os.path.abspath(__file__))
MODELS = [("gpt4o", "GPT-4o"), ("qwen", "Qwen2.5-72B"), ("dsv25", "DeepSeek-V2.5")]
RUNS = ("run1", "run2", "run3")
CONTEXTS = ("context_template", "context_narrative", "context_distractor")
REscored = set()   # (result folder, question_id, context) pairs re-scored
_CACHE = {}


def load(path):
    with open(os.path.join(ROOT, path)) as f:
        return {q["question_id"]: q for q in map(json.loads, filter(str.strip, f))}


def _norm(s):
    return str(s).strip().lower().replace("_", " ")


def is_count(question):
    q = (question or "").lower()
    return "how many" in q or "number of" in q


def evaluate(arch, d, gold):
    """The comparison used by the experiment scripts (A0_llm_only.py; A1-A3 evaluate())."""
    if arch == "A0":
        predicted = str(d.get("predicted")).strip().lower()
        if isinstance(gold, list):
            return {p.strip() for p in predicted.split(",")} == {str(g).strip().lower() for g in gold}
        return predicted == str(gold).strip().lower()
    if is_count(d.get("question")):
        if not d.get("count"):
            return False
        try:
            return d["count"] == int(str(gold).strip("[]'\" "))
        except (ValueError, TypeError):
            return False
    if not d.get("predicted"):
        return False
    gt = {_norm(g) for g in gold} if isinstance(gold, list) else {_norm(gold)}
    return {_norm(p) for p in d["predicted"]} == gt


def answered(d):
    if is_count(d.get("question")) and "count" in d:
        return bool(d.get("count"))
    p = d.get("predicted")
    return p.strip() != "" if isinstance(p, str) else bool(p)


def score_run(arch, folder, system, questions):
    """Per context: (correct, answered) over the questions in `questions`."""
    key = (folder, system, id(questions))
    if key in _CACHE:
        return _CACHE[key]
    path = os.path.join(ROOT, "results", folder, f"{system}.json")
    with open(path) as f:
        res = json.load(f)["results"]
    out = {}
    for c in CONTEXTS:
        details = {d["question_id"]: d for d in res[c]["details"]}
        missing = set(questions) - set(details)
        if missing:
            raise SystemExit(f"{path} {c}: {len(missing)} question(s) missing, e.g. {sorted(missing)[:3]}")
        cor = ans = 0
        for qid, q in questions.items():
            d = details[qid]
            ok = d["correct"]
            if _norm(json.dumps(d["ground_truth"])) != _norm(json.dumps(q["ground_truth"])):
                ok = evaluate(arch, d, q["ground_truth"])
                REscored.add((folder, qid, c))
            cor += bool(ok)
            ans += answered(d)
        out[c] = (cor, ans)
    _CACHE[key] = out
    return out


def mean_se(xs):
    return st.mean(xs), (st.stdev(xs) / len(xs) ** 0.5 if len(xs) > 1 else 0.0)


def cell(arch, model, system, questions, contexts):
    rec, prec = [], []
    n = len(questions) * len(contexts)
    for run in RUNS:
        tag = "A3_crow" if (arch == "A3" and system == "crow") else arch
        s = score_run(arch, f"{tag}_{model}_{run}", system, questions)
        cor = sum(s[c][0] for c in contexts)
        ans = sum(s[c][1] for c in contexts)
        rec.append(100 * cor / n)
        prec.append(100 * cor / ans if ans else 0.0)
    (r, rse), (p, pse) = mean_se(rec), mean_se(prec)
    return f"{r:5.1f}±{rse:3.1f} / {p:5.1f}±{pse:3.1f}"


def table(title, archs, system, questions):
    print(f"\n{title}  (recall / precision, mean ± SE over 3 runs)")
    cols = [("Template", CONTEXTS[:1]), ("Narrative", CONTEXTS[1:2]), ("Distractors", CONTEXTS[2:]), ("Total", CONTEXTS)]
    print(f"{'':6}{'':15}" + "".join(f"{h:>26}" for h, _ in cols))
    for arch in archs:
        for model, name in MODELS:
            print(f"{arch:6}{name:15}" + "".join(f"{cell(arch, model, system, questions, cs):>26}" for _, cs in cols))


if __name__ == "__main__":
    table("Eskimo, 100 questions (Table 2)", ("A0", "A1", "A2", "A3"), "eskimo", load("data/eskimo.jsonl"))
    table("Eskimo, 80 questions", ("A3",), "eskimo", load("questions_80/eskimo_80.jsonl"))
    table("Crow, 80 questions", ("A3",), "crow", load("questions_80/crow_80.jsonl"))
    print(f"\nre-scored answer/context pairs (gold differs from the stored one): {len(REscored)}")
