"""
A1 — LLM-generated queries (matches the draft's methodology).

Architecture (per the paper):
  * The RULE block is a FIXED style block (RULE_STYLE) that the model reproduces
    inside its program — the model does NOT invent the rules per question.
  * Per question, the model (a) extracts the facts and (b) writes the Prolog QUERY.
  * So what the LLM authors per question is the facts + the query; the rules are fixed.

Representation (acyclic):
  FACTS (extracted): mother/father/son/daughter, spouse (both directions), man/woman.
  RULES (fixed block): parent, gender, all relations derived from the four primitives.

Run:  QUERY only via LLM.  python3 A1_LLM_queries.py eskimo
Needs OPENAI_API_KEY in .env, prolog_worker.py beside this file, data in DATA_DIR.
"""

import os, sys, json, glob, re, subprocess
from openai import OpenAI
from collections import defaultdict
from dotenv import load_dotenv

load_dotenv()
client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))

MODEL = os.environ.get("OPENAI_MODEL", "gpt-4o")  # pin a dated snapshot in .env for the rerun
RUN = os.environ.get("RUN", "")  # e.g. RUN=run1 writes to new folders and never reuses cached outputs
SUFFIX = f"_{RUN}" if RUN else ""
RESULTS_DIR = f"results/A1{SUFFIX}"
PL_DIR = f"prolog_files/A1{SUFFIX}"
DATA_DIR = "data"
QUERY_TIMEOUT = 20

os.makedirs(RESULTS_DIR, exist_ok=True)
os.makedirs(PL_DIR, exist_ok=True)

SYSTEM_PROMPT = """Text-to-Prolog Reasoning Agent (SWI-Prolog + PySwip)

You convert a family description into a COMPLETE, self-contained SWI-Prolog
program (facts + rules) that answers the QUESTION by inference.

REPRESENTATION:
- Extract the directly-stated relations as FACTS:
      mother(Child, Mother).   father(Child, Father).
      son(Parent, Son).        daughter(Parent, Daughter).
- Marriage is symmetric: assert spouse('A','B'). spouse('B','A').
- You MAY assert man('X'). / woman('X'). when gender is explicit; the rules below
  also infer gender from the gendered relations, so missing man/woman is tolerated.
- Do NOT define parent via mother (the rules derive parent FROM mother/father).
"""

RULE_STYLE = """% ---- derive parent/2 from the extracted relation facts ----
parent(C, P) :- mother(C, P).
parent(C, P) :- father(C, P).
parent(C, P) :- son(P, C).
parent(C, P) :- daughter(P, C).

% ---- derive gender from the extracted relations ----
woman(M) :- mother(_, M).
man(F)   :- father(_, F).
man(S)   :- son(_, S).
woman(D) :- daughter(_, D).
male(X)   :- man(X).
female(X) :- woman(X).

% ---- spouse is an extracted FACT; husband/wife derived ----
husband(W, H) :- spouse(W, H), man(H).
wife(H, W)    :- spouse(H, W), woman(W).

% ---- siblings ----
sibling(X, Y) :- parent(X, P), parent(Y, P), X \\== Y.
brother(X, B) :- sibling(X, B), man(B).
sister(X, S)  :- sibling(X, S), woman(S).
child(P, C)   :- parent(C, P).

% ---- grandparents ----
grandparent(X, G)          :- parent(X, P), parent(P, G).
grandfather(X, G)          :- grandparent(X, G), man(G).
grandmother(X, G)          :- grandparent(X, G), woman(G).
maternal_grandfather(X, G) :- mother(X, M), father(M, G).
maternal_grandmother(X, G) :- mother(X, M), mother(M, G).
paternal_grandfather(X, G) :- father(X, F), father(F, G).
paternal_grandmother(X, G) :- father(X, F), mother(F, G).
grandchild(G, X)           :- grandparent(X, G).

% ---- uncles / aunts ----
uncle(X, U)          :- parent(X, P), sibling(P, U), man(U).
aunt(X, A)           :- parent(X, P), sibling(P, A), woman(A).
paternal_uncle(X, U) :- father(X, F), sibling(F, U), man(U).
maternal_uncle(X, U) :- mother(X, M), sibling(M, U), man(U).
paternal_aunt(X, A)  :- father(X, F), sibling(F, A), woman(A).
maternal_aunt(X, A)  :- mother(X, M), sibling(M, A), woman(A).

% ---- cousins ----
cousin(X, Y) :- parent(X, P1), parent(Y, P2), sibling(P1, P2), X \\== Y."""

ALL_PREDS = ("parent/2, mother/2, father/2, son/2, daughter/2, man/1, woman/1, "
             "male/1, female/1, spouse/2, husband/2, wife/2, sibling/2, brother/2, "
             "sister/2, child/2, grandparent/2, grandfather/2, grandmother/2, "
             "maternal_grandfather/2, maternal_grandmother/2, paternal_grandfather/2, "
             "paternal_grandmother/2, grandchild/2, uncle/2, aunt/2, paternal_uncle/2, "
             "maternal_uncle/2, paternal_aunt/2, maternal_aunt/2, cousin/2")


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


def llm_generate(prompt, max_tokens=1000):
    resp = client.chat.completions.create(
        model=MODEL, messages=[{"role": "user", "content": prompt}], max_tokens=max_tokens,
        temperature=0)
    _log_api(resp)
    return resp.choices[0].message.content.strip()


def generate_prolog_kb(context, question, question_id, context_type):
    prompt = (
        f"{SYSTEM_PROMPT}\n\nTEXT:\n{context}\n\nQUESTION:\n{question}\n\n"
        f"INSTRUCTIONS — produce ONE complete SWI-Prolog program:\n"
        f"1. Extract every stated relation as a FACT (mother/father/son/daughter, argument orders above).\n"
        f"2. For every marriage, assert spouse in BOTH directions.\n"
        f"3. Reproduce EXACTLY this rule block (do not modify or reorder it); put the facts ABOVE it:\n\n"
        f"{RULE_STYLE}\n\n"
        f"Use single-quoted atoms with names EXACTLY as in the TEXT, e.g. 'Kimberly Johnson'. "
        f"Return ONLY valid SWI-Prolog (facts + the rules). No markdown, no explanation, no ?- queries.\nProlog program:"
    )
    pl_code = llm_generate(prompt)
    pl_code = pl_code.replace("```prolog", "").replace("```pl", "").replace("```", "").strip()
    pl_code = re.sub(r"^\?-.*$", "", pl_code, flags=re.MULTILINE).strip()
    pl_code = re.sub(r"'([^']*)'", lambda m: "'" + m.group(1).replace("_", " ") + "'", pl_code)
    header = f":- discontiguous {ALL_PREDS}.\n:- dynamic {ALL_PREDS}.\n\n"
    pl_code = header + pl_code
    pl_path = f"{PL_DIR}/{question_id}_{context_type}.pl"
    with open(pl_path, "w") as f:
        f.write(pl_code)
    return pl_path, pl_code


WORKER_SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "prolog_worker.py")


def run_prolog_query(pl_path, query_str, timeout=QUERY_TIMEOUT):
    try:
        abs_path = os.path.abspath(pl_path)
        result = subprocess.run([sys.executable, WORKER_SCRIPT, abs_path, query_str],
                                capture_output=True, text=True, timeout=timeout)
        if result.returncode == 0 and result.stdout.strip():
            return json.loads(result.stdout.strip().splitlines()[-1]).get("result", []), None
        return [], (result.stderr.strip() or "Prolog subprocess failed")
    except subprocess.TimeoutExpired:
        return [], "Timeout"
    except Exception as e:
        return [], str(e)


def run_count_query(pl_path, query_str, timeout=QUERY_TIMEOUT):
    """For counting questions: Prolog collects the distinct answers with findall/3 + sort/2 and
    counts them with length/2 (see prolog_worker.py). Returns (answers, count, error)."""
    try:
        abs_path = os.path.abspath(pl_path)
        result = subprocess.run([sys.executable, WORKER_SCRIPT, abs_path, query_str, "--count"],
                                capture_output=True, text=True, timeout=timeout)
        if result.returncode == 0 and result.stdout.strip():
            data = json.loads(result.stdout.strip().splitlines()[-1])
            answers, count = data.get("result", []), data.get("count")
            if count and not answers:
                answers = [str(count)]  # the query only returned a number
            return answers, count, data.get("error")
        return [], None, (result.stderr.strip() or "Prolog subprocess failed")
    except subprocess.TimeoutExpired:
        return [], None, "Timeout"
    except Exception as e:
        return [], None, str(e)


def load_prolog_kb(pl_path):
    if not os.path.exists(pl_path):
        return None, False
    _, error = run_prolog_query(pl_path, "true")
    return (None, False) if error else (pl_path, True)


def generate_prolog_query(context, question, pl_code):
    prompt = (
        f"Convert the QUESTION into a single Prolog query against the KB.\n\n"
        f"TEXT:\n{context}\n\nQUESTION:\n{question}\n\nPROLOG KB:\n{pl_code}\n\n"
        f"RULES:\n"
        f"- Use 'Who' (capital W) as the single unbound answer variable.\n"
        f"- Convention rel(Subject, Answer): the named person FIRST, 'Who' SECOND. "
        f"Example: \"Who is X's mother?\" -> mother('X', Who).\n"
        f"- Map the wording to the EXACT predicate. Do NOT invent predicate names.\n"
        f"- Names in single quotes EXACTLY as in the KB. End with a period, no wrapper.\nQuery:"
    )
    result = llm_generate(prompt, max_tokens=64)
    result = result.replace("```prolog", "").replace("```pl", "").replace("```", "").strip()
    for line in result.split("\n"):
        line = line.strip().rstrip(".")
        if line and line[0].islower() and "(" in line and ")" in line and "Who" in line:
            return line
    return result.rstrip(".")


def _norm(s): return str(s).strip().lower().replace("_", " ")

def _is_count_question(q):
    q = (q or "").lower()
    return "how many" in q or "number of" in q

def evaluate(predicted_list, ground_truth, question="", count=None):
    if _is_count_question(question):
        # the count is computed in Prolog (run_count_query); 0 or no count = no answer
        if not count:
            return False
        try:
            return count == int(str(ground_truth).strip("[]'\" "))
        except (ValueError, TypeError):
            return False
    if not predicted_list: return False
    predicted = {_norm(p) for p in predicted_list}
    gt = {_norm(g) for g in ground_truth} if isinstance(ground_truth, list) else {_norm(ground_truth)}
    return predicted == gt


def accuracy(results):
    return round(sum(r["correct"] for r in results) / len(results) * 100, 2) if results else 0

def accuracy_per_hop(results):
    hop = defaultdict(lambda: {"correct": 0, "total": 0})
    for r in results:
        hop[r["n_hops"]]["total"] += 1
        if r["correct"]: hop[r["n_hops"]]["correct"] += 1
    return {h: round(v["correct"]/v["total"]*100, 2) for h, v in hop.items()}


def run_context(questions, context_key):
    results = []
    for i, q in enumerate(questions):
        try:
            qid = q["question_id"]; context = q[context_key]
            question = q["question_text"]; ground_truth = q["ground_truth"]
            pl_path, pl_code = generate_prolog_kb(context, question, qid, context_key.replace("context_", ""))
            prolog, loaded = load_prolog_kb(pl_path)
            if not loaded:
                _, load_err = run_prolog_query(pl_path, "true")
                results.append({"question_id": qid, "n_hops": q["n_hops"], "context_type": context_key,
                    "question": question, "ground_truth": ground_truth, "prolog_query": "",
                    "predicted": [], "correct": False, "error": f"Prolog load failed: {load_err}"})
                continue
            query_str = generate_prolog_query(context, question, pl_code)
            if _is_count_question(question):
                predicted, n_found, exec_error = run_count_query(prolog, query_str)
            else:
                predicted, exec_error = run_prolog_query(prolog, query_str)
                n_found = None
            results.append({"question_id": qid, "n_hops": q["n_hops"], "context_type": context_key,
                "question": question, "ground_truth": ground_truth, "prolog_query": query_str,
                "predicted": predicted, "count": n_found, "correct": evaluate(predicted, ground_truth, question, n_found), "error": exec_error})
        except Exception as e:
            results.append({"question_id": q.get("question_id", i), "n_hops": q.get("n_hops", 0),
                "context_type": context_key, "question": q.get("question_text", ""),
                "ground_truth": q.get("ground_truth", ""), "prolog_query": "",
                "predicted": [], "correct": False, "error": str(e)})
    return results


def run_system(jsonl_path):
    system_name = os.path.basename(jsonl_path).replace(".jsonl", "")
    out_path = f"{RESULTS_DIR}/{system_name}.json"
    with open(jsonl_path) as f:
        questions = [json.loads(line) for line in f]
    print(f"   {system_name}: {len(questions)} questions")
    all_results = {}
    for ctx in ["context_template", "context_narrative", "context_distractor"]:
        print(f"    Running {ctx}...")
        results = run_context(questions, ctx)
        all_results[ctx] = {"accuracy": accuracy(results), "hop_acc": accuracy_per_hop(results), "details": results}
        print(f"     {ctx}: {all_results[ctx]['accuracy']}%")
    output = {"system": system_name, "condition": "A1 — LLM-generated queries (fixed rule block)",
              "model": MODEL, "n_questions": len(questions), "results": all_results}
    with open(out_path, "w") as f:
        json.dump(output, f, indent=2)
    print(f"   {system_name} done | t:{all_results['context_template']['accuracy']}% | "
          f"n:{all_results['context_narrative']['accuracy']}% | d:{all_results['context_distractor']['accuracy']}%")


if __name__ == "__main__":
    only = sys.argv[1] if len(sys.argv) > 1 else None
    target = f"{DATA_DIR}/{only}.jsonl" if only else None
    jsonl_files = [target] if (target and os.path.exists(target)) else sorted(glob.glob(f"{DATA_DIR}/*.jsonl"))
    if not jsonl_files:
        print(f"No .jsonl in '{DATA_DIR}/'" + (f" for '{only}'" if only else ""))
    else:
        print(f"A1 — LLM-generated queries (fixed rule block) | model={MODEL}\n" + "="*50)
        for fpath in jsonl_files:
            print(f"\nSystem: {os.path.basename(fpath).replace('.jsonl','').upper()}")
            run_system(fpath)
        print(f"\nDone — results in {RESULTS_DIR}/")
