"""Topic 09's free agent with changed tools. Levels 0 and 5 are topic 09's, called as they are.

5n   real names: the starting table list shows real table names per database, never `database.table`
5g   checked answer: `answer` runs the query first; an error goes back to the agent, which keeps going.
     Only a query that runs can end the task, except on the last step, where any answer is final.
5ng  both
"""

from __future__ import annotations

from typing import Callable

from agentflow import levels as af
from agentflow.levels import AGENT_MAX_STEPS, PREVIEW_ROWS, RUN_TIMEOUT_S, Ctx
from agentflow.prompts import AGENT_LAST, AGENT_STEP, BAD_ACTION, NO_SQL, STEP, read_action, render_action
from pokayoke.prompts import ANSWER_REJECTED, agent_intro, render_real_cards
from shared import patterns
from sqlblame.warehouse import render_cards
from sqlloop.data import db_path
from sqlloop.execute import run_sql
from sqlloop.prompts import render_result
from sqlloop.schema import render_schema

__all__ = ["LEVELS", "Ctx", "solve"]

LEVELS = ("0", "5", "5n", "5g", "5ng")
FLAGS = {"5n": (True, False), "5g": (False, True), "5ng": (True, True)}  # (real_names, checked)


def _agent(q, ctx: Ctx, cards, path_of, real_names: bool, checked: bool) -> dict:
    """Topic 09's _agent, with the two switches. Same tools, labels, observations and step cap."""
    out = {"db": None, "sql": "", "stop": "", "handoff": False}
    dbs = {d.lower(): d for d in sorted({c.db_id for c in cards})}
    table_list = render_real_cards(cards) if real_names else render_cards(cards)
    system = agent_intro(real_names, checked).format(cards=table_list, max_steps=AGENT_MAX_STEPS)
    evidence = q.evidence or "(none)"
    state = {"last": False, "rejected": 0, "step": 0, "rejections": []}

    def call(n, history, last):
        state["last"], state["step"] = last, n
        steps = "\n".join(STEP.format(action=a, observation=o) for a, o in history)
        prompt = AGENT_STEP.format(question=q.question, evidence=evidence, history=f"\n{steps}\n" if history else "",
                                   n=n, max_steps=AGENT_MAX_STEPS, last=AGENT_LAST if last else "")
        return ctx.llm(prompt, cached_system=system, model=ctx.model, label=f"agent-{n}", tracker=ctx.tracker)

    def on_database(fn, needs_sql=True):
        def tool(args):
            db = dbs.get(args.get("database", "").lower())
            if db is None:
                return f"Unknown database {args.get('database', '')!r}. Use one from the list."
            if needs_sql and not args["sql"]:
                return NO_SQL
            return fn(db, args["sql"])
        return tool

    def preview(db, sql):
        r = run_sql(path_of(db), sql, timeout_s=RUN_TIMEOUT_S, max_rows=PREVIEW_ROWS)
        return render_result(r.rows, r.n_rows, r.error, PREVIEW_ROWS).strip()

    def answer(db, sql):
        if checked and not state["last"]:
            r = run_sql(path_of(db), sql, timeout_s=RUN_TIMEOUT_S, max_rows=PREVIEW_ROWS)
            if r.error:
                state["rejected"] += 1
                state["rejections"].append({"step": state["step"], "sql": sql, "error": r.error})
                return ANSWER_REJECTED.format(error=r.error)
        return patterns.Final((db, sql))

    tools = {"describe": on_database(lambda db, _sql: render_schema(path_of(db)), needs_sql=False),
             "run_sql": on_database(preview),
             "answer": on_database(answer)}
    run = patterns.agent_loop(call, read_action, tools, AGENT_MAX_STEPS,
                              render=lambda name, args, _text: render_action(name, args), bad_action=BAD_ACTION)
    extra = {"rejected": state["rejected"], "rejections": state["rejections"]} if checked else {}
    if run.final is None:
        return {**out, "stop": "cap", "steps": run.steps, "trace": run.trace, **extra}
    db, sql = run.final
    return {**out, "db": db, "sql": sql, "stop": "answer", "steps": run.steps, "trace": run.trace, **extra}


def solve(q, level: str, ctx: Ctx, cards, path_of: Callable = db_path) -> dict:
    if level not in LEVELS:
        raise ValueError(f"unknown level {level!r}")
    if level in ("0", "5"):
        return af.solve(q, level, ctx, cards, path_of=path_of)
    real_names, checked = FLAGS[level]
    return _agent(q, ctx, cards, path_of, real_names, checked)
