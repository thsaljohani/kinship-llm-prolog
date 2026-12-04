"""
A3: Windsor approach, GPT-4o.

The model writes a kinship rule library ONCE, over man/1, woman/1, parent/2 and spouse/2.
The prompt asks it to test each rule on the House of Windsor; the code does not execute
those tests. The library and its plain-English phrasings are cached in
prolog_files/A3_<run>/_windsor_library.pl and _windsor_english.txt (delete them to
regenerate). For each question the model then (1) extracts base facts from the context and
(2) maps the question onto one of the library's relations as a Prolog query.

Usage:  python3 A3_windsor.py eskimo [limit]
        python3 A3_windsor.py crow [limit]

Eskimo and Crow use the same pipeline and prompts. The only difference is that the Crow library
prompt (LIBRARY_PROMPT_CROW) is the Windsor prompt with the kinship system named ("as understood in
the Crow kinship system") and one sentence asking for the basic genealogical relations as well as the
Crow-specific categories; no definitions are given, the model defines the Crow relations itself. Each system
has its own library and output folders: results/A3_<run>/ for Eskimo and
results/A3_crow_<run>/ for Crow.
"""

import os
import sys
import json
import glob
import re
import subprocess
from collections import defaultdict
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()
client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))

MODEL = os.environ.get("OPENAI_MODEL", "gpt-4o")  # pin a dated snapshot in .env for the rerun
MODEL_NAME = MODEL
RUN = os.environ.get("RUN", "")  # e.g. RUN=run1 writes to new folders and never reuses cached outputs
SUFFIX = f"_{RUN}" if RUN else ""
SYSTEM = sys.argv[1] if len(sys.argv) > 1 else "eskimo"   # "eskimo" | "crow"
if SYSTEM not in ("eskimo", "crow"):
    sys.exit("Usage: python3 A3_windsor.py eskimo|crow [limit]")
SYS_TAG = "" if SYSTEM == "eskimo" else f"_{SYSTEM}"   # Eskimo keeps its original folder names
RESULTS_DIR = f"results/A3{SYS_TAG}{SUFFIX}"
PL_DIR = f"prolog_files/A3{SYS_TAG}{SUFFIX}"
DATA_DIR = "data"
QUERY_TIMEOUT = 20
WORKER_SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "prolog_worker.py")

# the model generates these ONCE and caches them (delete to regenerate)
WINDSOR_LIB_PATH = os.path.join(PL_DIR, "_windsor_library.pl")
WINDSOR_ENGLISH_PATH = os.path.join(PL_DIR, "_windsor_english.txt")

os.makedirs(RESULTS_DIR, exist_ok=True)
os.makedirs(PL_DIR, exist_ok=True)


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


def llm_generate(prompt, max_tokens=900):
    resp = client.chat.completions.create(
        model=MODEL, messages=[{"role": "user", "content": prompt}],
        max_tokens=max_tokens, temperature=0,
    )
    _log_api(resp)
    return resp.choices[0].message.content.strip()


def _strip_code(s):
    s = s.replace("```prolog", "").replace("```pl", "").replace("```", "").strip()
    s = re.sub(r"^\?-.*$", "", s, flags=re.MULTILINE).strip()
    return s


FACTS_PROMPT = """Extract ONLY base facts from the family TEXT, using these predicates only:
    parent(Parent, Child).   man(Person).   woman(Person).   spouse(A, B).

CONVENTION:
- parent(P, C) means "P is a parent of C" (parent FIRST).
    "Margaret is Kimberly's mother" -> parent('Margaret','Kimberly').  woman('Margaret').
    "Alexander is Emily's father"    -> parent('Alexander','Emily').    man('Alexander').
- Marriage is symmetric: "A and B are married / A is B's husband" -> spouse('A','B'). spouse('B','A').
- Directly stated sibling: when the text says "A is B's brother/sister" (or they are siblings),
  they share a parent. Introduce ONE shared parent atom and link BOTH to it, so sibling relations
  can be derived: "Thomas is Michelle's brother" ->
      parent('Shared Parent of Michelle Williams', 'Michelle Williams').
      parent('Shared Parent of Michelle Williams', 'Thomas Williams').
      man('Thomas Williams').
  Use a distinct, descriptive shared-parent name per sibling group (e.g. 'Shared Parent of <one
  sibling full name>') and reuse the SAME shared-parent atom for every sibling in that group.
- Assert man/woman for every person whose sex is implied by any relation word.
- Use each person's FULL name EXACTLY as first introduced; if they are later called by
  a short/first name only, STILL use the full name in every fact.
- Extract EVERY stated link, including intermediate relatives mentioned only in passing
  (e.g. a shared grandparent), so multi-step relations can be derived.

Use single-quoted atoms with names EXACTLY as in the TEXT. One fact per line, each
ending with a period. Do not invent people. Return ONLY facts (parent/man/woman/
spouse) — no rules, no markdown, no explanation.

TEXT:
{context}

Facts:"""

WINDSOR_QUERY_PROMPT = """You have this background library of kin relations (already defined and tested) and their
plain-English phrasings.

PROLOG PREDICATES (names and bodies):
{library}

ENGLISH PHRASINGS OF EACH RELATION:
{english}

Convert the QUESTION into ONE Prolog query that uses ONLY the predicate NAMES defined above
(plus the four primitives man/1, woman/1, parent/2, spouse/2). Bind the asked-for person to the
variable 'Who' and put the named person in single quotes EXACTLY as written in the question,
preserving spaces and capital letters (e.g. 'Justin Williams', NOT justin_williams). The
underscore_style names in the library comments are only examples; do NOT reformat the question's
name to that style.

- Match the question's relation to one of the relations above using the English phrasings.
- Use ONLY predicate names that appear in the library above, plus man/1, woman/1, parent/2,
  spouse/2. Do NOT invent a predicate (e.g. do not write brother/2 if it is not defined above;
  use the sibling predicate with man/woman instead).
- Side-specific questions (maternal/paternal uncle/aunt/grandparent) map to the matching
  maternal_*/paternal_* predicate in the library (e.g. maternal_uncle(Who, 'X')). If for any
  reason that predicate is absent, compose it: maternal uncle = mother(M,'X'), sibling(Who,M), man(Who);
  paternal uncle = father(F,'X'), sibling(Who,F), man(Who); aunt likewise with woman(Who).
- If the relation is a chain (e.g. "X's mother's sibling's child"), compose the defined predicates
  with shared intermediate variables so only 'Who' is unbound.
- If the question asks 'how many' / 'number of', just write the plain query listing the relatives.

Output ONE line: the goal(s) binding Who, no trailing period, no wrapper.

QUESTION:
{question}

Query:"""

ALL_PREDS = ("parent/2, man/1, woman/1, spouse/2, mother/2, father/2, child/2, son/2, "
             "daughter/2, sibling/2, brother/2, sister/2, grandparent/2, grandfather/2, "
             "grandmother/2, grandchild/2, grandson/2, granddaughter/2, great_grandparent/2, "
             "great_grandfather/2, great_grandmother/2, great_grandson/2, great_granddaughter/2, "
             "ancestor/2, descendant/2, uncle/2, aunt/2, nephew/2, niece/2, "
             "great_uncle/2, great_aunt/2, great_nephew/2, great_niece/2, "
             "cousin/2, male_first_cousin/2, female_first_cousin/2, "
             "male_first_cousin_once_removed/2, female_first_cousin_once_removed/2, "
             "male_second_cousin/2, female_second_cousin/2, husband/2, wife/2, "
             "father_in_law/2, mother_in_law/2, parent_in_law/2, son_in_law/2, daughter_in_law/2, "
             "brother_in_law/2, sister_in_law/2, uncle_in_law/2, aunt_in_law/2, "
             "nephew_in_law/2, niece_in_law/2, male_first_cousin_in_law/2, "
             "female_first_cousin_in_law/2, male_second_cousin_in_law/2, "
             "female_second_cousin_in_law/2, step_parent/2, step_father/2, step_mother/2, "
             "step_child/2, step_son/2, step_daughter/2, step_sibling/2, step_brother/2, "
             "step_sister/2, half_sibling/2, half_brother/2, half_sister/2, "
             "maternal_grandfather/2, maternal_grandmother/2, paternal_grandfather/2, "
             "paternal_grandmother/2, maternal_uncle/2, maternal_aunt/2, paternal_uncle/2, "
             "paternal_aunt/2")


WINDSOR_LIBRARY_PROMPT = """You are interested in determining whether there is a kin relationship between a given pair of \
individuals where within the set comprising the two of them and their spouses, at least two share \
a common ancestor at most three generations back. For this purpose, consider in turn each unique \
kin relationship of this kind; express the underlying rule(s) as a Prolog predicate of arity 2, \
whose clauses only contain the predicates man/1, woman/1, parent/2 and spouse/2 in the body, then \
test the correctness of the definition on a pair of members of the Royal House of Windsor that \
share the same kin relationship. If the definition does not match your example, revise it and try \
again until you are successful, then optimise the order of body literals to reduce the number of \
uninstantiated variables as you read through the list of literals in the body. Export all \
definitions into a Prolog file in which each Prolog predicate is preceded by a commented out text \
mapping all the variables in its body to the individuals from the House of Windsor on which the \
predicate was tested.

Follow these requirements so the rules behave correctly when queried over a plain facts database:
1. The two arguments are rel(X, Y) meaning "X is the <relation> of Y" (the relative first, the
   anchor person second), so e.g. father(X,Y) means X is the father of Y.
2. Whenever two people in a body could otherwise unify with the SAME individual but must be
   distinct (siblings, cousins, a person and their relative), add an explicit inequality such as
   X \\= Y, or PX \\= PY for the two distinct parents of cousins. A person must never qualify as
   their own sibling/cousin/uncle, etc.
3. Define both side-specific forms where they exist: maternal_uncle/maternal_aunt/
   maternal_grandfather/maternal_grandmother via the MOTHER, and the paternal_* forms via the
   FATHER (e.g. maternal_uncle(X,Y) :- mother(M,Y), brother(X,M)). Keep the generic uncle/aunt too.
4. Use only man/1, woman/1, parent/2, spouse/2 (and previously-defined predicates) in bodies, and
   only logical variables — never put a specific person's name inside a clause body.

Return ONLY the Prolog file content (rules with their preceding comment lines), no extra prose."""

# Crow: the supervisor's Windsor prompt, word for word, with only the kinship system named. The
# model defines the Crow categories from its own knowledge (no definitions are given). The
# submitted version used a prompt with hand-written Crow definitions, some of which differ from
# KinshipQA's (classificatory parents included the real parent; cross-cousin included FZC).
# One added sentence (no definitions): without it GPT-4o returned a 10-predicate library with no
# mother/father/sibling and no Crow-specific category (test on 8 Nov).
_CROW_A = "whether there is a kin relationship between"
_CROW_B = "consider in turn each unique kin relationship of this kind;"
_CROW_C = "\n\nFollow these requirements"
assert all(WINDSOR_LIBRARY_PROMPT.count(x) == 1 for x in (_CROW_A, _CROW_B, _CROW_C))
LIBRARY_PROMPT_CROW = (WINDSOR_LIBRARY_PROMPT
    .replace(_CROW_A, "whether there is a kin relationship, as understood in the Crow kinship system, between")
    .replace(_CROW_B, "consider in turn each unique kin relationship of this kind in the Crow kinship system;")
    .replace(_CROW_C, " Define both the basic genealogical relations (mother, father, son, daughter, child, "
                      "brother, sister, sibling, grandchild) and the kin categories that are specific to the "
                      "Crow kinship system." + _CROW_C))


WINDSOR_ENGLISH_PROMPT = """Below is a Prolog file of kin-relation definitions. For each of the definitions in the file, \
spell out the corresponding relation in all the possible ways in plain English that you can think \
of (e.g.: someone's daughter's son = the son of the daughter of someone). Produce a plain text \
mapping from each predicate name to its English phrasings, one predicate per block.

Also add a final block titled "COMPOSED CHAINS" that explains, in plain English, how to read a \
possessive chain of several relations spanning multiple generations and turn it into a sequence of \
the predicates above linked by shared intermediate variables. USE ONLY the predicate names that \
appear in the Prolog file above (for a brother/sister step, use the sibling predicate plus man/woman; \
do NOT invent predicates such as brother/2 if they are not defined above). Give a few worked \
examples of increasing depth, e.g.:
  "X's father's sibling's children" = the children of a sibling of the father of X
        -> father(F, X), sibling(S, F), parent(S, Who)
  "X's paternal uncle's grandchildren" = the grandchildren of the paternal uncle of X
        -> paternal_uncle(U, X), parent(C, U), parent(Who, C)
Make clear that EVERY step of the chain must appear as its own literal, the last step binds Who, \
intermediate people are fresh variables shared between consecutive steps, and a "maternal/paternal \
uncle/aunt" step should prefer the ready maternal_*/paternal_* predicate when one exists.

PROLOG FILE:
{library}

Return ONLY the text mapping, no extra prose."""


def generate_windsor_library():
    """Step 1: the model defines all relations once and self-tests them on the House of Windsor."""
    if os.path.exists(WINDSOR_LIB_PATH):
        return open(WINDSOR_LIB_PATH).read()
    print("   [Windsor] generating self-tested rule library (one big call)...")
    prompt = LIBRARY_PROMPT_CROW if SYSTEM == "crow" else WINDSOR_LIBRARY_PROMPT
    code = _strip_code(llm_generate(prompt, max_tokens=3000))
    with open(WINDSOR_LIB_PATH, "w") as f:
        f.write(code)
    print(f"   [Windsor] library saved to {WINDSOR_LIB_PATH}")
    return code


def generate_windsor_english(library):
    """Step 2: the model enumerates every plain-English phrasing of each defined relation."""
    if os.path.exists(WINDSOR_ENGLISH_PATH):
        return open(WINDSOR_ENGLISH_PATH).read()
    print("   [Windsor] generating plain-English variants...")
    text = llm_generate(WINDSOR_ENGLISH_PROMPT.format(library=library), max_tokens=3000)
    with open(WINDSOR_ENGLISH_PATH, "w") as f:
        f.write(text)
    print(f"   [Windsor] English variants saved to {WINDSOR_ENGLISH_PATH}")
    return text


def load_windsor_background():
    """Generate (or load cached) the model's OWN self-tested library + English phrasings."""
    library = generate_windsor_library()
    english = generate_windsor_english(library)
    rules_only = "\n".join(l for l in library.splitlines() if not l.strip().startswith("%"))
    return library, english, rules_only


def generate_facts(context):
    raw = _strip_code(llm_generate(FACTS_PROMPT.format(context=context)))
    kept = []
    for line in raw.splitlines():
        s = line.strip()
        if re.match(r"^(parent|man|woman|spouse)\s*\(", s):
            kept.append(s if s.endswith(".") else s + ".")
    facts = "\n".join(kept)
    facts = re.sub(r"'([^']*)'", lambda m: "'" + m.group(1).replace("_", " ") + "'", facts)
    return facts


def run_prolog_query(pl_path, query_str, timeout=QUERY_TIMEOUT):
    try:
        abs_path = os.path.abspath(pl_path)
        result = subprocess.run(
            [sys.executable, WORKER_SCRIPT, abs_path, query_str],
            capture_output=True, text=True, timeout=timeout,
        )
        if result.returncode == 0 and result.stdout.strip():
            data = json.loads(result.stdout.strip().splitlines()[-1])
            return data.get("result", []), data.get("error")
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


_LIB, _ENG, _RULES = "", "", ""


# Same guard as A2 (copied unchanged from A2_deterministic.py): the extracted facts are the only
# definition of the primitives. A library clause whose head is parent/man/woman/spouse (e.g.
# parent(X,Y) :- father(X,Y) next to father(X,Y) :- parent(X,Y)) makes Prolog loop until the
# timeout. None of the libraries used in the submitted version has such a clause.
PRIMITIVE_HEADS = ("parent", "man", "woman", "spouse")


def sanitize_library(code):
    """Make the model-generated library safe:
       - drop any clause that REDEFINES a primitive (parent/man/woman/spouse),
         which is what causes father<->parent cycles (timeouts) and makes the
         library ignore the extracted spouse/parent facts.
       Helper predicates the model invents (e.g. married/2) are left alone; the
       unknown=fail flag in the header turns any still-undefined call into a
       silent failure instead of an existence_error crash.
    """
    # drop comment lines, then split into clauses on the clause-terminating period
    body = "\n".join(l for l in code.splitlines() if not l.strip().startswith("%"))
    clauses = re.split(r"\.(?=\s|$)", body)
    kept, dropped = [], 0
    for cl in clauses:
        s = cl.strip()
        if not s:
            continue
        head = s.split(":-")[0].strip()
        functor = re.match(r"([a-z_][A-Za-z0-9_]*)", head)
        if functor and functor.group(1) in PRIMITIVE_HEADS:
            dropped += 1
            continue  # primitive must stay FACTS-only
        kept.append(s + ".")
    return "\n".join(kept), dropped


def generate_prolog_kb_windsor(context, question, question_id, context_type):
    facts = generate_facts(context)
    header = (":- set_prolog_flag(unknown, fail).\n"
              f":- discontiguous {ALL_PREDS}.\n:- dynamic {ALL_PREDS}.\n\n")
    pl_code = (header + "% ===== extracted facts (primitives) =====\n" + facts +
               "\n\n% ===== Windsor library (LLM-generated, comments stripped) =====\n"
               + _RULES + "\n")
    pl_path = f"{PL_DIR}/{question_id}_{context_type}.pl"
    with open(pl_path, "w") as f:
        f.write(pl_code)
    raw = _strip_code(llm_generate(
        WINDSOR_QUERY_PROMPT.format(library=_LIB, english=_ENG, question=question),
        max_tokens=200))
    query_line = ""
    for line in raw.split("\n"):
        line = line.strip().rstrip(".")
        if line and line[0].islower() and "(" in line and "Who" in line:
            query_line = line
            break
    if not query_line:
        query_line = raw.strip().rstrip(".")
    # safety net: if the model lowercased/underscored the subject (windsor style),
    # restore the verbatim name taken from the question itself
    subj = _subject_from_question(question)
    if subj:
        underscored = subj.lower().replace(" ", "_")
        query_line = query_line.replace("'%s'" % underscored, "'%s'" % subj)
    return pl_path, pl_code, query_line


def _subject_from_question(question):
    q = re.sub(r"^In the .*? system,\s*", "", question.strip(), flags=re.I)
    q = re.sub(r"^list all of\s*", "", q, flags=re.I)   # Crow phrasing; no Eskimo question starts so
    q = re.sub(r"^who (?:is|are)(?: specifically)?\s*", "", q, flags=re.I)
    q = re.sub(r"^how many .*? does\s*", "", q, flags=re.I)
    m = re.match(r"(.+?)'s ", q) or re.match(r"(.+?) have", q)
    return m.group(1).strip().rstrip("?").strip() if m else None


def _norm(s):
    return str(s).strip().lower().replace("_", " ")


def _is_count_question(question):
    q = (question or "").lower()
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
    if not predicted_list:
        return False
    predicted = {_norm(p) for p in predicted_list}
    gt = {_norm(g) for g in ground_truth} if isinstance(ground_truth, list) else {_norm(ground_truth)}
    return predicted == gt


def accuracy(results):
    return round(sum(r["correct"] for r in results) / len(results) * 100, 2) if results else 0


def accuracy_per_hop(results):
    hop = defaultdict(lambda: {"c": 0, "t": 0})
    for r in results:
        hop[r["n_hops"]]["t"] += 1
        if r["correct"]:
            hop[r["n_hops"]]["c"] += 1
    return {h: round(v["c"] / v["t"] * 100, 2) for h, v in hop.items()}


CONTEXTS = ["context_template", "context_narrative", "context_distractor"]


def process_one(q, context_key):
    try:
        qid = q["question_id"]
        context = q[context_key]
        question = q["question_text"]
        ground_truth = q["ground_truth"]
        pl_path, pl_code, query_str = generate_prolog_kb_windsor(
            context, question, qid, context_key.replace("context_", ""))
        prolog, loaded = load_prolog_kb(pl_path)
        if not loaded:
            _, load_err = run_prolog_query(pl_path, "true")
            return {"question_id": qid, "n_hops": q["n_hops"], "context_type": context_key,
                    "question": question, "ground_truth": ground_truth, "prolog_query": query_str,
                    "predicted": [], "correct": False, "error": f"Prolog load failed: {load_err}"}
        if _is_count_question(question):
            predicted, n_found, exec_error = run_count_query(prolog, query_str)
        else:
            predicted, exec_error = run_prolog_query(prolog, query_str)
            n_found = None
        correct = evaluate(predicted, ground_truth, question, n_found)
        return {"question_id": qid, "n_hops": q["n_hops"], "context_type": context_key,
                "question": question, "ground_truth": ground_truth, "prolog_query": query_str,
                "predicted": predicted, "count": n_found, "correct": correct, "error": exec_error}
    except Exception as e:
        return {"question_id": q.get("question_id"), "n_hops": q.get("n_hops", 0),
                "context_type": context_key, "question": q.get("question_text", ""),
                "ground_truth": q.get("ground_truth", ""), "prolog_query": "",
                "predicted": [], "correct": False, "error": str(e)}


def run_system(jsonl_path, limit=None):
    global _LIB, _ENG, _RULES
    system_name = os.path.basename(jsonl_path).replace(".jsonl", "")
    out_path = f"{RESULTS_DIR}/{system_name}.json"
    progress_path = f"{RESULTS_DIR}/{system_name}_progress.json"

    with open(jsonl_path) as f:
        questions = [json.loads(line) for line in f]

    progress = json.load(open(progress_path)) if os.path.exists(progress_path) else {}
    already = sum(1 for qid in progress if all(c in progress[qid] for c in CONTEXTS))
    print(f"   {system_name}: {len(questions)} questions | {already} already done")

    _LIB, _ENG, _RULES = load_windsor_background()
    _RULES, n_dropped = sanitize_library(_RULES)
    print(f"   library: {n_dropped} clause(s) redefining a primitive removed (parent/man/woman/spouse)")
    print(f"   [Windsor/GPT] using LLM-generated library: {WINDSOR_LIB_PATH}")

    processed = 0
    for q in questions:
        qid = str(q["question_id"])
        done_ctx = progress.get(qid, {})
        if all(c in done_ctx for c in CONTEXTS):
            continue
        if limit is not None and processed >= limit:
            break
        for ctx in CONTEXTS:
            if ctx not in done_ctx:
                done_ctx[ctx] = process_one(q, ctx)
        progress[qid] = done_ctx
        processed += 1
        json.dump(progress, open(progress_path, "w"), indent=2)
        if processed % 5 == 0:
            print(f"     ...{processed} new questions done this run")

    all_results = {}
    for ctx in CONTEXTS:
        details = [progress[qid][ctx] for qid in progress if ctx in progress[qid]]
        all_results[ctx] = {"accuracy": accuracy(details),
                            "hop_acc": accuracy_per_hop(details), "details": details}
    done_now = sum(1 for qid in progress if all(c in progress[qid] for c in CONTEXTS))
    output = {"system": system_name,
              "condition": f"A3 — Windsor (LLM-generated {SYSTEM} library, generated once)",
              "model": MODEL_NAME, "n_questions": len(questions), "n_completed": done_now,
              "results": all_results}
    json.dump(output, open(out_path, "w"), indent=2)
    status = "COMPLETE" if done_now >= len(questions) else f"PARTIAL ({done_now}/{len(questions)})"
    print(f"   {system_name} [{status}] | "
          f"template: {all_results['context_template']['accuracy']}% | "
          f"narrative: {all_results['context_narrative']['accuracy']}% | "
          f"distractor: {all_results['context_distractor']['accuracy']}%")


if __name__ == "__main__":
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else None
    # one system per call: each system has its own library and output folders
    targets = [f"{DATA_DIR}/{SYSTEM}.jsonl"]
    targets = [t for t in targets if os.path.exists(t)]
    if not targets:
        print("No .jsonl files found.")
    else:
        print(f"A3 — Windsor (LLM-generated library) | model={MODEL_NAME}\n" + "=" * 50)
        for fpath in targets:
            print(f"\nSystem: {os.path.basename(fpath).replace('.jsonl','').upper()}")
            run_system(fpath, limit=limit)
        print(f"\nDone — results in {RESULTS_DIR}/")
