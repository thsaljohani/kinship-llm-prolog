"""
Worker script: loads a single Prolog KB and executes a query.
Run as subprocess to avoid PySwip global state conflicts.

Usage: python prolog_worker.py <pl_path> <query_str> [--count]
Outputs JSON to stdout: {"result": [...], "count": N or null, "error": null}

All answers are collected and counted inside Prolog, with built-in predicates only
(the generated programs set the `unknown` flag to fail, which also stops library autoloading):
    findall(Ans, (Query, nonvar(Ans)), All), sort(All, Set), length(Set, N)
sort/2 removes duplicate answers (a sibling found through both parents appears once).
The answer variable is Who when the query has it, otherwise the first variable in the query.

If the query already aggregates (findall/setof/bagof/aggregate_all), it is run as written:
the list it builds is passed through sort/2 and length/2, or, if it only binds a number,
that number is the count.
"""
import sys
import json
import re

pl_path = sys.argv[1]
query_str = sys.argv[2].strip().rstrip(".").strip()
want_count = "--count" in sys.argv[3:]

AGGREGATE = re.compile(r"\b(findall|setof|bagof|aggregate_all)\s*\(")


def variables(query):
    """Named variables outside quoted atoms and strings, in order of appearance."""
    bare = re.sub(r"'(?:[^'\\]|\\.)*'|\"(?:[^\"\\]|\\.)*\"", " ", query)
    seen = []
    for v in re.findall(r"\b[A-Z_][A-Za-z0-9_]*\b", bare):
        if v != "_" and v not in seen:
            seen.append(v)
    return seen


def text(value):
    return value.decode() if isinstance(value, bytes) else str(value)


def answers(values):
    return [text(v) for v in values if not text(v).startswith("_")]


def emit(result, count, error=None):
    print(json.dumps({"result": result, "count": count if want_count else None, "error": error}))


try:
    from pyswip import Prolog
    p = Prolog()
    p.consult(pl_path)
    names = variables(query_str)

    if not names:
        # nothing to collect (e.g. the load check "true"): just run the goal
        list(p.query(query_str))
        emit([], None)

    elif AGGREGATE.search(query_str):
        first = next(p.query(query_str), None)
        if first is None:
            emit([], 0)
        else:
            list_var = next((v for v in names if isinstance(first.get(v), list)), None)
            if list_var:
                b = next(p.query(f"{query_str}, sort({list_var}, KF_Set_), length(KF_Set_, KF_N_)"))
                emit(answers(b["KF_Set_"]), int(b["KF_N_"]))
            else:
                number = next((first[v] for v in reversed(names) if isinstance(first.get(v), int)), None)
                emit([], number)

    else:
        var = "Who" if "Who" in names else names[0]
        b = next(p.query(f"findall({var}, (({query_str}), nonvar({var})), KF_All_), "
                         f"sort(KF_All_, KF_Set_), length(KF_Set_, KF_N_)"))
        emit(answers(b["KF_Set_"]), int(b["KF_N_"]))
except Exception as e:
    print(json.dumps({"result": [], "count": None, "error": str(e)}))
