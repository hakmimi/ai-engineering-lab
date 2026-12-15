from jsonfmt.read import lenient_read, norm, same, strict_read


def test_strict_level1_takes_last_answer_line():
    assert strict_read("1", "3 + 4 = 7\nAnswer: 7") == "7"
    assert strict_read("1", "Answer: 5 maybe\nno, recheck\nAnswer: 7\n") == "7"


def test_strict_level1_bold_answer_is_format_broken_but_lenient_reads_it():
    text = "3 + 4 = 7\n**Answer:** 7"
    assert strict_read("1", text) is None
    assert lenient_read("gsm8k", text) == "7"


def test_strict_level1_without_answer_line_is_broken():
    assert strict_read("1", "The total is 7.") is None
    assert lenient_read("gsm8k", "The total is 7.") == "7"


def test_strict_json_levels():
    assert strict_read("2", '{"reasoning": "3+4", "answer": "7"}') == "7"
    assert strict_read("3", ' {"reasoning": "3+4", "answer": 7} \n') == "7"
    assert strict_read("2", '{"reasoning": "3+4"}') is None
    assert strict_read("2", '[1, 2]') is None
    assert strict_read("2", 'Here: {"answer": "7"}') is None


def test_fenced_json_is_broken_for_strict_and_read_by_lenient():
    text = '```json\n{"reasoning": "3+4", "answer": "7"}\n```'
    assert strict_read("2", text) is None
    assert lenient_read("gsm8k", text) == "7"


def test_lenient_finds_answer_key_in_broken_json():
    text = '{"reasoning": "he said "hi" then 3+4", "answer": "7"}'  # unescaped quotes: not valid JSON
    assert strict_read("2", text) is None
    assert lenient_read("gsm8k", text) == "7"


def test_gsm8k_norm_and_same():
    assert same("gsm8k", "$1,080.00", "1080")
    assert same("gsm8k", "18", "18") and same("gsm8k", "2.50", "2.5") and same("gsm8k", "-3", "-3")
    assert not same("gsm8k", "18 dollars", "18")
    assert not same("gsm8k", None, "18") and not same("gsm8k", "", "18")
    assert norm("gsm8k", "1,000") == "1000" and norm("gsm8k", "abc") is None


def test_gsm8k_lenient_takes_number_inside_the_field():
    assert same("gsm8k", lenient_read("gsm8k", '{"reasoning": "..", "answer": "18 dollars"}'), "18")
    assert lenient_read("gsm8k", "Answer: $1,080 in total") == "1,080"


def test_lastletter_norm_and_lenient():
    assert same("lastletter", ' "Y A J O" ', "yajo")
    assert same("lastletter", "`yajo`", "yajo")
    assert not same("lastletter", "yaj", "yajo")
    assert lenient_read("lastletter", "The letters are y, a, j, o, so we get yajo.") == "yajo"
    assert lenient_read("lastletter", "Answer: yajo") == "yajo"
    assert lenient_read("lastletter", "nothing useful") is None or len(lenient_read("lastletter", "nothing useful")) == 4


def test_lenient_prefers_answer_key_over_answer_line():
    assert lenient_read("gsm8k", 'Answer: 5\n{"reasoning": "x", "answer": "7"}') == "7"


def test_every_real_gsm8k_key_is_a_number():
    import json

    from jsonfmt.paths import DATA_DIR

    key = json.loads((DATA_DIR / "key.json").read_text(encoding="utf-8"))
    assert key and all(norm("gsm8k", v) is not None for v in key.values())


def test_markup_around_the_value_is_not_a_wrong_answer():  # review fix 1
    assert strict_read("1", "x\nAnswer: **18**") == "**18**"
    for v in ("**18**", r"\(18\)", r"$\boxed{18}$", "`18`", "18."):
        assert same("gsm8k", v, "18"), v
    for v in ("yajo.", "**yajo**", "_yajo_", r"\(yajo\)"):
        assert same("lastletter", v, "yajo"), v
    assert same("gsm8k", "2.5.", "2.5") and not same("gsm8k", "18 dollars", "18")


def test_lenient_number_inside_the_value():  # review fix 5
    assert lenient_read("gsm8k", "Answer: 18 (6 x 3)") == "18"
    assert lenient_read("gsm8k", '{"reasoning": "r", "answer": "18 (3 boxes of 6)"}') == "18"
    assert lenient_read("gsm8k", "Answer: 3 x 6 = 18") == "18"
    assert same("gsm8k", lenient_read("gsm8k", "Answer: 1 080"), "1080")
