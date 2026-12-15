"""Run both question placements with the unchanged topic 13 packs and scorer."""
from functools import partial
from pathlib import Path

from contextrot.ask import question_text, system_text
from contextrot.run import main as run_context_experiment

TOPIC = Path(__file__).resolve().parents[1]
RUNS = TOPIC / "runs"


def layout(pack, statement, *, before):
    rules, separator, pack_body = system_text(pack).partition("\n\n# The pack\n\n")
    if not separator:
        raise ValueError("Pack boundary missing from the shared prompt")
    document = "# The pack\n\n" + pack_body
    query = question_text(pack, statement)
    pieces = (query, document) if before else (document, query)
    return "\n\n".join(pieces), rules


def main(argv=None):
    return run_context_experiment(argv, levels=("0", "A", "B"), runs_dir=RUNS,
                                  pack_levels={"A": "2", "B": "2"},
                                  layouts={"A": partial(layout, before=False), "B": partial(layout, before=True)},
                                  model_name="gpt-6-luna", run_label="t14")


if __name__ == "__main__":
    raise SystemExit(main())
