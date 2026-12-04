"""Build the 80-question Eskimo and Crow samples with the same category x hop distribution.

  python3 make_80.py data/eskimo.jsonl data/crow.jsonl OUTDIR

Fixed exclusions (reasons in selection_80.json):
  - Crow: the 10 questions whose answer is a relation name (no Eskimo counterpart).
  - Crow: crow_0233, crow_0299 ("sisters" questions whose subjects have no sisters).
  - Both: Category 3 with 2 hops ("how many grandchildren"; the narrative omits the grandchildren).
  - Eskimo: Category 4 with 4 hops (the Crow sample has none).
Then, in every (category, hops) cell, the sample with more questions is reduced to the other's
count by random.Random(42).sample over the cell's questions sorted by question_id.
"""
import hashlib, json, random, re, sys
from collections import Counter, defaultdict

SEED = 42
esk_path, crow_path, out = sys.argv[1], sys.argv[2], sys.argv[3]
load = lambda p: [json.loads(l) for l in open(p) if l.strip()]
E, C = load(esk_path), load(crow_path)
cell = lambda q: (q["category"], q["n_hops"])

excluded = {"eskimo": {}, "crow": {}}
def drop(system, Q, pred, reason):
    keep = []
    for q in Q:
        if pred(q): excluded[system][q["question_id"]] = reason
        else: keep.append(q)
    return keep

C = drop("crow", C, lambda q: re.search(r"\b(is|are) called\b", q["question_text"]), "answer is a relation name")
C = drop("crow", C, lambda q: q["question_id"] in ("crow_0233", "crow_0299"), "'sisters' question; the subject has no sisters")
E = drop("eskimo", E, lambda q: cell(q) == (3, 2), "how many grandchildren; the narrative omits the grandchildren")
C = drop("crow", C, lambda q: cell(q) == (3, 2), "how many grandchildren; the narrative omits the grandchildren")
E = drop("eskimo", E, lambda q: cell(q) == (4, 4), "Category 4 with 4 hops; none in the Crow sample")

byE, byC = defaultdict(list), defaultdict(list)
for q in E: byE[cell(q)].append(q)
for q in C: byC[cell(q)].append(q)
rng = random.Random(SEED)
sel = {"eskimo": [], "crow": []}
for k in sorted(set(byE) | set(byC)):
    n = min(len(byE[k]), len(byC[k]))
    for system, by in (("eskimo", byE), ("crow", byC)):
        qs = sorted(by[k], key=lambda q: q["question_id"])
        if len(qs) > n:
            keep_ids = {q["question_id"] for q in rng.sample(qs, n)}
            for q in qs:
                if q["question_id"] not in keep_ids:
                    excluded[system][q["question_id"]] = f"random reduction of cell {k} to {n} (seed {SEED})"
            qs = [q for q in qs if q["question_id"] in keep_ids]
        sel[system] += qs

orig = {"eskimo": load(esk_path), "crow": load(crow_path)}
info = {"seed": SEED, "method": __doc__.strip(), "systems": {}}
for system in ("eskimo", "crow"):
    ids = {q["question_id"] for q in sel[system]}
    rows = [q for q in orig[system] if q["question_id"] in ids]          # original file order
    path = f"{out}/{system}_80.jsonl"
    with open(path, "w") as f:
        for q in rows: f.write(json.dumps(q, ensure_ascii=False) + "\n")
    info["systems"][system] = {
        "source_sha256": hashlib.sha256(open(esk_path if system == "eskimo" else crow_path, "rb").read()).hexdigest()[:12],
        "output_sha256": hashlib.sha256(open(path, "rb").read()).hexdigest()[:12],
        "n": len(rows),
        "distribution": {f"cat{c} / {h} hops": n for (c, h), n in sorted(Counter(map(cell, rows)).items())},
        "included": [q["question_id"] for q in rows],
        "excluded": dict(sorted(excluded[system].items())),
    }
json.dump(info, open(f"{out}/selection_80.json", "w"), indent=1, ensure_ascii=False)
for s, v in info["systems"].items():
    print(s, v["n"], v["distribution"], "excluded", len(v["excluded"]), "sha", v["output_sha256"])
