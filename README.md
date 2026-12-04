# LLM + Prolog for kinship reasoning (IJCLR 2026)

Code, data, outputs and generated rule libraries for the IJCLR 2026 paper *Kinship Reasoning as a Testbed for Neuro-Symbolic Architectures: Comparing LLM–Prolog Integration Strategies and Assessing Cultural Bias*.

The paper studies the division of labour between an LLM and Prolog for kinship question answering on KinshipQA. Four architectures (A0–A3) are run with three LLMs on the Eskimo system (100 questions, three context types), and A3 is also run on the Crow system (100 questions).

| Model | Served by | Identifier used |
|---|---|---|
| GPT-4o | OpenAI API | `gpt-4o-2024-08-06` |
| Qwen2.5-72B-Instruct | vLLM 0.15.1, one node with 4 GPUs (Isambard-AI) | `qwen` |
| DeepSeek-V2.5-1210 | vLLM 0.15.1, one node with 4 GPUs, 40 GiB CPU offload (Isambard-AI) | `dsv25` |

All calls use `temperature=0`. Each model has three runs (`run1`, `run2`, `run3`).

## Architectures

| | Script | What the LLM does | What Prolog does |
|---|---|---|---|
| A0 | `A0_llm_only.py` | answers the question directly | nothing |
| A1 | `A1_llm_queries.py` | per question, extracts the facts and writes the query, inside a program that reproduces a fixed rule block | runs the program |
| A2 | `A2_deterministic.py` | generates a rule library once; per question, extracts base facts | a parser builds the query from the question; Prolog answers it over facts + library |
| A3 | `A3_windsor.py` | generates a rule library once, prompted to test each rule on the House of Windsor (the code does not run those tests), plus plain-English phrasings; per question, extracts base facts and maps the question onto one library relation as a query | answers the query over facts + library |

`prolog_worker.py` runs one Prolog query in a separate process (SWI-Prolog + `pyswip`).

## Repository layout

```
data/                     eskimo.jsonl, crow.jsonl, LICENSE-KinshipQA
results/<arch>_<model>_<run>/
    eskimo.json | crow.json   per-question answers, gold answers and scores
    api_log.jsonl             one line per LLM call: model returned, system_fingerprint,
                              finish_reason, token counts
prolog_files/<arch>_<model>_<run>/
    _rule_library.pl          A2 library
    _windsor_library.pl       A3 library
    _windsor_english.txt      A3 plain-English phrasings
questions_80/             matched 80-question Eskimo and Crow samples (A3 comparison):
    eskimo_80.jsonl, crow_80.jsonl, make_80.py, selection_80.json
score.py                  recomputes every table of the paper from results/
run_gpt4o.sh              runs one GPT-4o run (all architectures)
isambard/                 Slurm jobs for Qwen and DeepSeek, environment setup, preflight checks
release_check.sh          checks run before every push (secrets, file versions)
```

`<arch>` is `A0`, `A1`, `A2`, `A3` (Eskimo) or `A3_crow`. The per-question Prolog programs (about 10,800 files) are published as `prolog_files.zip` with the GitHub release.

## Data

`data/eskimo.jsonl` and `data/crow.jsonl` are 100-question samples from KinshipQA (Sun and Kazakov, *Kinship Data Benchmark for Multi-hop Reasoning*, EMNLP 2026), released under the MIT License (`data/LICENSE-KinshipQA`; source: https://github.com/TiandaSun/Kinship-Data-Benchmark-for-Multi-hop-Reasoning). The family trees, questions, gold answers and template contexts come from KinshipQA. The narrative and distractor versions of each context were generated with gemma4:26b.

Two gold answers were corrected.

Table 2 (A0–A3 on Eskimo) uses all 100 Eskimo questions. The comparison of A3 on Eskimo and Crow uses matched 80-question samples (`questions_80/`), with the same number of questions in every (category, hops) cell. `questions_80/make_80.py` builds them from `data/`: it removes a fixed set of questions that have no counterpart in the other system or that the contexts cannot answer, then reduces each cell to the smaller of the two counts with `random.Random(42)`. `selection_80.json` lists every included and excluded question with the reason.

```bash
python3 questions_80/make_80.py data/eskimo.jsonl data/crow.jsonl questions_80
```

## Results

`python3 score.py` recomputes the tables from `results/` and the question files. Recall = correct / questions; precision = correct / answered; mean over run1–run3 ± standard error; "Total" pools the three contexts. Gold answers are taken from the question files, so stored answers whose gold answer was later corrected are re-scored (27 answer/context pairs). Output:

```

Eskimo, 100 questions (Table 2)  (recall / precision, mean ± SE over 3 runs)
                                       Template                 Narrative               Distractors                     Total
A0    GPT-4o               81.0±0.0 /  81.0±0.0      78.0±0.6 /  79.6±0.6      77.7±0.3 /  78.5±0.3      78.9±0.2 /  79.7±0.2
A0    Qwen2.5-72B          90.0±0.0 /  90.0±0.0      90.0±0.0 /  90.0±0.0      80.0±0.0 /  80.0±0.0      86.7±0.0 /  86.7±0.0
A0    DeepSeek-V2.5        84.0±0.0 /  84.0±0.0      83.0±0.0 /  83.0±0.0      80.0±0.0 /  80.0±0.0      82.3±0.0 /  82.3±0.0
A1    GPT-4o               51.3±1.5 /  80.2±0.8      43.0±0.6 /  87.2±0.5      42.7±1.2 /  83.7±1.7      45.7±1.0 /  83.4±0.7
A1    Qwen2.5-72B          43.0±0.0 /  87.8±0.0      34.0±0.0 /  79.7±1.2      37.7±0.3 /  80.7±0.1      38.2±0.1 /  82.9±0.4
A1    DeepSeek-V2.5        28.0±0.0 /  73.7±0.0      24.0±0.0 /  80.0±0.0      25.0±0.0 /  75.8±0.0      25.7±0.0 /  76.2±0.0
A2    GPT-4o               90.7±0.3 / 100.0±0.0      88.3±0.3 / 100.0±0.0      87.3±0.7 / 100.0±0.0      88.8±0.1 / 100.0±0.0
A2    Qwen2.5-72B          69.7±0.3 / 100.0±0.0      68.0±0.6 / 100.0±0.0      55.0±1.0 /  93.2±0.1      64.2±0.5 /  98.0±0.0
A2    DeepSeek-V2.5        81.7±0.7 /  99.6±0.4      80.0±1.5 / 100.0±0.0      71.7±0.9 /  98.2±0.4      77.8±1.0 /  99.3±0.3
A3    GPT-4o               77.7±1.9 /  99.6±0.4      73.0±1.0 / 100.0±0.0      64.3±0.9 / 100.0±0.0      71.7±1.2 /  99.8±0.2
A3    Qwen2.5-72B          47.7±0.3 /  92.3±1.1      43.7±0.3 /  91.6±1.2      44.0±0.0 /  91.7±1.1      45.1±0.2 /  91.9±1.1
A3    DeepSeek-V2.5        53.7±1.5 /  86.1±0.2      49.3±0.7 /  93.1±0.6      50.3±0.3 /  92.6±0.0      51.1±0.4 /  90.4±0.2

Eskimo, 80 questions  (recall / precision, mean ± SE over 3 runs)
                                       Template                 Narrative               Distractors                     Total
A3    GPT-4o               83.8±1.9 / 100.0±0.0      79.2±1.7 / 100.0±0.0      72.1±0.4 / 100.0±0.0      78.3±1.2 / 100.0±0.0
A3    Qwen2.5-72B          50.4±0.4 /  93.1±1.3      50.4±0.4 /  93.1±1.3      50.8±0.4 /  93.9±0.8      50.6±0.4 /  93.3±1.1
A3    DeepSeek-V2.5        63.3±1.8 /  95.0±1.3      57.9±0.8 /  99.3±0.7      57.9±0.4 / 100.0±0.0      59.7±0.5 /  97.9±0.7

Crow, 80 questions  (recall / precision, mean ± SE over 3 runs)
                                       Template                 Narrative               Distractors                     Total
A3    GPT-4o               68.8±0.0 /  85.9±0.0      66.2±1.9 /  86.4±0.4      57.1±1.1 /  83.5±1.1      64.0±0.5 /  85.4±0.3
A3    Qwen2.5-72B          53.8±0.0 /  79.6±0.0      53.8±0.0 /  79.6±0.0      45.4±0.4 /  76.2±0.6      51.0±0.1 /  78.6±0.2
A3    DeepSeek-V2.5        50.8±1.1 /  80.3±0.6      47.5±1.3 /  83.3±0.8      46.2±0.0 /  81.6±0.6      48.2±0.7 /  81.7±0.6

re-scored answer/context pairs (gold differs from the stored one): 27
```

## Rule libraries

A2 and A3 generate their rule library once, in run1, and save it in `prolog_files/<arch>_<model>_run1/`. A script that finds the library already there uses it instead of generating a new one. Run2 and run3 copy the run1 library, so the three runs of a model share one library. The sha256 hashes in `prolog_files/` confirm this for every model and architecture.

For GPT-4o and Qwen, the A3 Eskimo library was generated by the same model before run1 and was already in `prolog_files/A3_<model>_run1/` when run1 started, so its generation call is not in run1's `api_log.jsonl` (600 calls instead of 602).

When A3 loads a library, it drops any clause that redefines a primitive (`parent/2`, `man/1`, `woman/1`, `spouse/2`), as A2 does. Such a clause (for example `parent(X,Y) :- father(X,Y)` next to `father(X,Y) :- parent(X,Y)`) makes Prolog loop. The log of each run reports how many clauses were dropped.

The Crow library prompt is the Eskimo (Windsor) prompt with the kinship system named ("as understood in the Crow kinship system") and one added sentence asking for the basic genealogical relations as well as the Crow-specific categories. No definitions of the Crow categories are given; the model defines them itself.

## How to run

Requirements: Python (3.12 on Isambard), SWI-Prolog (10.0.2 on Isambard), and `pip install openai python-dotenv pyswip` (`pyswip==0.3.3` on Isambard).

Every script takes the system name (`eskimo` or `crow`; A0–A2 are run on `eskimo`) and reads three environment variables:

| Variable | Meaning |
|---|---|
| `RUN` | run tag, e.g. `gpt4o_run1`; outputs go to `results/<arch>_<RUN>/`. Always set it. |
| `OPENAI_MODEL` | model name (a dated snapshot for OpenAI, the served name for vLLM) |
| `OPENAI_BASE_URL` | unset for OpenAI; `http://127.0.0.1:8000/v1` for vLLM |

A2 and A3 resume from where they stopped: questions already in `results/.../*_progress.json` are skipped. A0 and A1 always run all questions.

### GPT-4o

```bash
export OPENAI_API_KEY=...            # in the terminal; never in a file in this folder
export OPENAI_MODEL=gpt-4o-2024-08-06
bash run_gpt4o.sh run1               # wait until it finishes
bash run_gpt4o.sh run2               # reuses run1's libraries
bash run_gpt4o.sh run3
```

### Qwen and DeepSeek on a Slurm cluster (Isambard-AI, aarch64)

```bash
bash isambard/setup_client_env.sh            # once: SWI-Prolog from source + Python venv
MODELS=/path/to/models bash isambard/preflight.sh
MODEL_DIR=/path/to/Qwen2.5-72B-Instruct sbatch isambard/qwen.sbatch run1
MODEL_DIR=/path/to/DeepSeek-V2.5-1210  sbatch isambard/deepseek25.sbatch run1
```

Each job starts a vLLM server on the node, waits for it, then runs `isambard/run_clients.sh`. Two options of `run_clients.sh` are useful for tests: `ARCHS="A3 A3_crow"` runs only some architectures, and `LIMIT=5` runs only the first five questions (A2, A3 and A3_crow).

## Changes from the submitted version

- All LLM calls use `temperature=0`. The original A0, A1 and A2 runs did not set it.
- Two open-weight models (Qwen2.5-72B-Instruct, DeepSeek-V2.5-1210) were added, and A3 was run on Crow. A3 on Eskimo and Crow is compared on matched 80-question samples.
- A2: "maternal great-grandparent" now follows the mother's mother's line, as in the benchmark. The original parser followed the mother's father's line, so it could not answer the 7 questions of this type.
- A3: the docstring and the `condition` label now say that the library is generated by the LLM. A3 drops library clauses that redefine a primitive (see above).
- A3 Crow: the submitted version used a prompt with hand-written Crow definitions, some of which differ from KinshipQA's (classificatory parents included the real parent; cross-cousin included FZC). It was replaced by the prompt described above.
- Answers are collected in Prolog, not in Python. `prolog_worker.py` runs every query as `findall(Who, (Query, nonvar(Who)), All), sort(All, Set)`, and for counting questions also `length(Set, N)`. `sort/2` removes duplicates, such as a sibling found through both parents. Only built-in predicates are used, because the generated programs set the `unknown` flag to `fail`, which also stops library autoloading.
- Counting questions are scored on the count Prolog returns. A count of 0 is treated as no answer: no gold answer in the sample is 0, and `findall/3` returns 0 whenever nothing is found.
- If a query already aggregates (the LLM wrote `findall/3` and `length/2` itself, as A1 sometimes does), it runs as written, and its list goes through `sort/2` and `length/2`. The original worker returned the number or the list as a single answer, which the scorer counted as one item.
- Every API call is logged to `api_log.jsonl`.

## Provenance

| File here | Original file | Date |
|---|---|---|
| `A0_llm_only.py` | `experiment/test_conditionA_gpt (2).py` | 4 June 2026 |
| `A1_llm_queries.py` | `Code/A1_LLM_queries.py`, git commit `3c3172e` | 15 June 2026 |
| `A2_deterministic.py` | `Code/A2_eskimo.py` | 15 June 2026 |
| `A3_windsor.py` | `experiment/kinship_conditionB_windsor_gpt.py` | 9 June 2026 |

## Citation

If you use this code, please cite the IJCLR 2026 paper *Kinship Reasoning as a Testbed for Neuro-Symbolic Architectures: Comparing LLM–Prolog Integration Strategies and Assessing Cultural Bias*.

## License

Code: MIT (`LICENSE`). Data: MIT, © 2026 Tianda Sun (`data/LICENSE-KinshipQA`).
