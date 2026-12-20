from scheme_finder.profile import FIELDS, UNKNOWN
from scheme_finder.rules import MAYBE, NOT_ELIGIBLE, check_condition, evaluate_scheme, next_question
from scheme_finder.schemes import get_scheme, load_schemes

VALID_OPS = {"eq", "in", "gte", "lte", "between", "is_true", "is_false"}


def test_data_file_is_well_formed():
    for scheme in load_schemes():
        for key in ("id", "name", "benefit", "description", "conditions", "documents", "link", "source"):
            assert key in scheme, f"{scheme.get('id')} missing {key}"
        assert scheme["link"].startswith("https://")
        for cond in scheme["conditions"]:
            for child in cond.get("any_of", [cond]):
                assert child["field"] in FIELDS, child["field"]
                assert child["op"] in VALID_OPS, child["op"]


def test_unknown_field_gives_none():
    assert check_condition({"field": "age", "op": "gte", "value": 18}, {}) is None
    assert check_condition({"field": "age", "op": "gte", "value": 18}, {"age": UNKNOWN}) is None


def test_between_is_inclusive():
    cond = {"field": "age", "op": "between", "value": [18, 40]}
    assert check_condition(cond, {"age": 18}) is True
    assert check_condition(cond, {"age": 40}) is True
    assert check_condition(cond, {"age": 41}) is False


def test_any_of_needs_only_one_true():
    cond = {"any_of": [{"field": "gender", "op": "eq", "value": "female"},
                       {"field": "category", "op": "in", "value": ["sc", "st"]}]}
    assert check_condition(cond, {"gender": "female"}) is True          # category not needed
    assert check_condition(cond, {"gender": "male"}) is None            # category still unknown
    assert check_condition(cond, {"gender": "male", "category": "general"}) is False


def test_one_failed_condition_means_not_eligible_even_with_unknowns():
    result = evaluate_scheme(get_scheme("atal_pension"), {"age": 55})
    assert result["status"] == NOT_ELIGIBLE
    assert result["failed"]


def test_partial_profile_is_maybe_with_missing_fields():
    result = evaluate_scheme(get_scheme("atal_pension"), {"age": 25})
    assert result["status"] == MAYBE
    assert set(result["unknown_fields"]) == {"has_bank_account", "is_income_tax_payer"}


def test_hindi_labels():
    result = evaluate_scheme(get_scheme("ayushman_senior"), {"age": 75}, lang="hi")
    assert result["status"] == "eligible"
    assert "आयु" in result["met"][0]


def test_first_question_is_the_most_useful_one():
    # age appears in the most schemes, so it should be asked first
    assert next_question(load_schemes(), {}) == "age"


def test_dont_know_is_not_asked_again():
    profile = {"age": UNKNOWN}
    assert next_question(load_schemes(), profile) != "age"


def test_no_questions_when_everything_is_decided():
    profile = {f: UNKNOWN for f in FIELDS}
    assert next_question(load_schemes(), profile) is None
