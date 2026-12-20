from scheme_finder.extract import extract_with_rules
from scheme_finder.profile import UNKNOWN, parse_answer, parse_money


def test_money_formats():
    assert parse_money("250000") == 250000
    assert parse_money("2.5 lakh") == 250000
    assert parse_money("1,20,000") == 120000
    assert parse_money("15k") == 15000
    assert parse_money("3 लाख") == 300000


def test_yes_no_in_english_and_hindi():
    assert parse_answer("has_bank_account", "yes") is True
    assert parse_answer("has_bank_account", "हाँ") is True
    assert parse_answer("has_bank_account", "nahi") is False


def test_choices_and_synonyms():
    assert parse_answer("gender", "महिला") == "female"
    assert parse_answer("occupation", "kisan") == "farmer"
    assert parse_answer("area", "village") == "rural"
    assert parse_answer("category", "SC") == "sc"


def test_bad_answer_returns_none_and_skip_returns_unknown():
    assert parse_answer("age", "abc") is None
    assert parse_answer("gender", "banana") is None
    assert parse_answer("age", "skip") == UNKNOWN


def test_free_text_extraction():
    found = extract_with_rules("I am a 28 year old SC woman, a student from a village")
    assert found == {"age": 28, "gender": "female", "occupation": "student", "category": "sc", "area": "rural"}


def test_woman_is_not_read_as_man():
    assert extract_with_rules("a woman")["gender"] == "female"


def test_hindi_free_text():
    found = extract_with_rules("मैं 65 साल का किसान हूँ, गाँव में रहता हूँ")
    assert found["age"] == 65 and found["occupation"] == "farmer" and found["area"] == "rural"


def test_whole_words_only():
    assert "gender" not in extract_with_rules("I am a manager")
    assert extract_with_rules("I am a man")["gender"] == "male"


def test_llm_extraction_falls_back_to_rules_when_llm_fails(monkeypatch):
    """No API key / no network must never break the app."""
    import sys
    import types

    from scheme_finder.extract import extract_with_llm

    fake = types.ModuleType("anthropic")

    def broken_client(*args, **kwargs):
        raise RuntimeError("no credentials")

    fake.Anthropic = broken_client
    monkeypatch.setitem(sys.modules, "anthropic", fake)
    assert extract_with_llm("I am a 30 year old farmer") == {"age": 30, "occupation": "farmer"}
