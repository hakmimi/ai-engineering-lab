"""Compare three one-call BIRD prompts with an unused held-out set."""
import argparse
import json
import random
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

from pokayoke.data import SEED, draw_new, load_set
from shared.llm import Tracker, cost_usd, llm_call, require_api_key
from shared.runs import over_ceiling, save_run, spent_so_far
from sqlloop import data
from sqlloop.execute import normalize_rows, run_sql, same_result
from sqlloop.models import Question
from sqlloop.prompts import SCHEMA_INTRO, read_sql, render_generate
from sqlloop.schema import render_schema

TOPIC = Path(__file__).resolve().parents[1]
RUNS = TOPIC / "runs"
MODEL = "gpt-6-luna"
LEVELS = ("1", "2", "3")
OLD_LINE = "Think it through in <thoughts></thoughts>, then put only the final query"
PLAIN = "Put only the final query"


def db_path(raw, db_id):
    return raw / "dev_databases" / db_id / f"{db_id}.sqlite"


def sets_and_examples(raw):
    rows = json.loads((raw / "mini_dev_sqlite.json").read_text(encoding="utf-8"))
    main = data.load_set("main")
    excluded = {q.qid for q in main + data.load_set("test") + load_set("new")}
    heldout = [Question(**r) for r in draw_new(rows, excluded)]
    main_dbs = {q.db_id for q in main}
    rng = random.Random(SEED)
    chosen = []
    unique = {r["question_id"]: r for r in rows}
    for difficulty in ("simple", "moderate", "challenging"):
        pool = sorted((r for r in unique.values() if r["question_id"] not in excluded
                       and r["db_id"] in main_dbs and r["difficulty"] == difficulty),
                      key=lambda r: r["question_id"])
        r = rng.choice(pool)
        q = Question(qid=r["question_id"], db_id=r["db_id"], question=r["question"], evidence=r["evidence"],
                     gold_sql=r["SQL"], difficulty=r["difficulty"])
        if run_sql(db_path(raw, q.db_id), q.gold_sql).error:
            raise ValueError(f"Example {q.qid} failed to execute")
        main_dbs.remove(q.db_id)
        chosen.append(q)
    return main, heldout, chosen


def prompt(q, level, examples):
    text = render_generate(q.question, q.evidence, [])
    line = "Think step by step, then put only the final query" if level == "2" else PLAIN
    text = text.replace(OLD_LINE, line)
    if level == "3":
        worked = "\n\n".join(f"Question: {e.question}\nHint: {e.evidence}\n<sql>{e.gold_sql}</sql>" for e in examples)
        text = text.replace("Hint from the person asking:", f"Worked examples:\n{worked}\n\nHint from the person asking:", 1)
    return text


def answer(q, level, examples, db, schema, gold, llm=llm_call):
    tracker = Tracker()
    try:
        text = llm(prompt(q, level, examples), cached_system=schema, model=MODEL,
                   tracker=tracker, label=f"t15-{level}", max_tokens=2000)
    except Exception as exc:
        return {"outcome": "api_error", "error": str(exc)[:300], "cost_usd": sum(map(cost_usd, tracker.records))}
    sql = read_sql(text)
    result = {"sql": sql, "response": text, "difficulty": q.difficulty,
              "calls": [asdict(c) for c in tracker.records], "cost_usd": sum(map(cost_usd, tracker.records))}
    if not sql:
        return {**result, "outcome": "unreadable"}
    pred = run_sql(db, sql)
    if pred.error:
        return {**result, "outcome": "sql_error", "error": pred.error}
    from hashlib import sha256
    canonical_rows = sorted(set(map(repr, normalize_rows(pred.rows))))
    fingerprint = sha256(repr(canonical_rows).encode()).hexdigest()
    outcome = "unscored" if gold is None else "right" if same_result(pred.rows, gold) else "wrong"
    return {**result, "fingerprint": fingerprint, "outcome": outcome}


def write_data(main, heldout, examples, raw):
    folder = TOPIC / "data"
    folder.mkdir(exist_ok=True)
    (folder / "heldout.json").write_text(json.dumps([asdict(q) for q in heldout], indent=2), encoding="utf-8")
    (folder / "examples.json").write_text(json.dumps([q.qid for q in examples]), encoding="utf-8")
    lines = ["# Main-set and example spot check", ""]
    simple = [q for q in main if q.difficulty == "simple"][:10]
    challenging = [q for q in main if q.difficulty == "challenging"][:10]
    for q in simple + challenging + examples:
        result = run_sql(db_path(raw, q.db_id), q.gold_sql, max_rows=5)
        lines += [f"## {q.qid} · {q.difficulty}", "", q.question, "", q.evidence or "", "",
                  "~~~sql", q.gold_sql, "~~~", "", f"Rows (first five): {result.rows!r}", ""]
    (TOPIC / "spot-check.md").write_text("\n".join(lines), encoding="utf-8")


def reasoning_smoke_passed():
    paths = sorted((RUNS / "main").glob("level-1-*.json"), reverse=True)
    for path in paths:
        run = json.loads(path.read_text(encoding="utf-8"))
        if run.get("limit") is not None and not run.get("partial"):
            results = [item for repeat in run["repeats"] for item in repeat["results"].values()]
            return bool(results and all(item["outcome"] != "api_error" for item in results)
                        and any(call.get("reasoning_tokens", 0) > 0 for item in results for call in item.get("calls", [])))
    return False


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, required=True)
    parser.add_argument("--build", action="store_true")
    parser.add_argument("--level", choices=LEVELS)
    parser.add_argument("--set", choices=("main", "heldout"), default="main")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--budget", type=float, default=1)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--yes", action="store_true")
    args = parser.parse_args(argv)
    if args.budget <= 0:
        parser.error("budget must be positive")
    if min(args.repeats, args.workers, args.limit if args.limit is not None else 1) < 1:
        parser.error("repeats, workers and limit must be positive")
    if args.limit is not None and args.set != "main":
        parser.error("smoke runs use the main set")
    main_set, heldout, examples = sets_and_examples(args.raw)
    if args.build:
        write_data(main_set, heldout, examples, args.raw)
        return 0
    if not args.level:
        parser.error("--level is required for runs")
    if [asdict(q) for q in heldout] != json.loads((TOPIC / "data/heldout.json").read_text(encoding="utf-8")):
        parser.error("the held-out draw differs from the recorded set")
    if [q.qid for q in examples] != json.loads((TOPIC / "data/examples.json").read_text(encoding="utf-8")):
        parser.error("the example draw differs from the recorded set")
    questions = (main_set if args.set == "main" else heldout)[:args.limit]
    estimate = len(questions) * args.repeats * {"1": .0005, "2": .0008, "3": .0006}[args.level]
    spent = spent_so_far(RUNS)
    print(f"Level {args.level}, {args.set}: {len(questions)} questions, {args.repeats} repeats. USD {estimate:.3f}.")
    if args.dry_run:
        return 0
    if estimate > args.budget or over_ceiling(spent, estimate):
        parser.error("run would exceed the budget")
    if args.limit is None and not reasoning_smoke_passed():
        parser.error("a complete main-set level 1 smoke run must record positive reasoning tokens")
    require_api_key(MODEL)
    if not args.yes and input("Run? [y/N] ").strip().lower() != "y":
        return 1
    dbs = {q.db_id: db_path(args.raw, q.db_id) for q in questions}
    schema = {db_id: SCHEMA_INTRO + render_schema(path) for db_id, path in dbs.items()}
    gold = {q.qid: run_sql(dbs[q.db_id], q.gold_sql) for q in questions}
    reference_errors = {str(qid): v.error for qid, v in gold.items() if v.error}
    if reference_errors:
        print(f"Reference execution errors: {reference_errors}")
    repeats, cost, partial = [], 0.0, True
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    try:
        with ThreadPoolExecutor(max_workers=args.workers) as executor:
            for _ in range(args.repeats):
                outcomes = {}
                for start in range(0, len(questions), args.workers):
                    if cost >= min(args.budget, 5 - spent):
                        break
                    batch = questions[start:start + args.workers]
                    future = [executor.submit(answer, q, args.level, examples, dbs[q.db_id],
                                              schema[q.db_id], gold[q.qid].rows) for q in batch]
                    for q, f in zip(batch, future):
                        result = f.result()
                        outcomes[str(q.qid)] = result
                        cost += result["cost_usd"]
                repeats.append({"results": outcomes})
                print(f"Repeat {len(repeats)}: {len(outcomes)} recorded, USD {cost:.4f}")
                if len(outcomes) < len(questions):
                    break
        partial = len(repeats) != args.repeats or any(len(r["results"]) != len(questions) for r in repeats)
    finally:
        print(save_run(RUNS, args.set, args.level, {"model": MODEL, "limit": args.limit, "partial": partial,
                                                   "cost_usd": cost, "repeats": repeats,
                                                   "reference_errors": reference_errors}, stamp=stamp))
    return int(partial)


if __name__ == "__main__":
    raise SystemExit(main())
