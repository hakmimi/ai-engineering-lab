from jsonfmt.data import Item
from jsonfmt.levels import MAX_OUTPUT_TOKENS, ask
from jsonfmt.prompts import FORMAT, LEVELS, SCHEMA, build_prompt
from shared.llm import Tracker

Q = "Tom has 3 apples and buys 4 more. How many?"


def test_levels_differ_only_in_format_part():
    stripped = {build_prompt(Q, lv).replace(FORMAT[lv], "") for lv in LEVELS}
    assert len(stripped) == 1
    assert FORMAT["2"] == FORMAT["3"] and FORMAT["1"] != FORMAT["2"]
    assert all(Q in build_prompt(Q, lv) and build_prompt(Q, lv).endswith(FORMAT[lv]) for lv in LEVELS)


def test_format_parts_are_the_designs_words():
    assert FORMAT["1"] == "Work it out step by step, then end with one last line: `Answer: <the final answer only>`."
    assert FORMAT["2"] == ("Work it out step by step. Reply with only a JSON object with two keys, in this order: "
                           "`reasoning` (your working) and `answer` (the final answer only).")


def test_schema_strict_shape():
    s = SCHEMA["schema"]
    assert list(s["properties"]) == ["reasoning", "answer"]
    assert all(v == {"type": "string"} for v in s["properties"].values())
    assert s["required"] == ["reasoning", "answer"] and s["additionalProperties"] is False and s["type"] == "object"


def test_ask_sends_schema_only_at_level_3():
    seen = []

    def fake(prompt, **kw):
        seen.append((prompt, kw))
        return "ok"

    for lv in LEVELS:
        assert ask(Item("gm01", Q), lv, llm=fake, model="gpt-6-luna", tracker=Tracker()) == "ok"
    assert [kw["json_schema"] for _, kw in seen] == [None, None, SCHEMA]
    assert all(kw["max_tokens"] == MAX_OUTPUT_TOKENS == 2000 for _, kw in seen)
    assert [p for p, _ in seen] == [build_prompt(Q, lv) for lv in LEVELS]
    assert all(kw["model"] == "gpt-6-luna" for _, kw in seen)
