"""Tests for the Streamlit web page. Skipped if streamlit is not installed."""

from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def press(at, label: str):
    next(b for b in at.button if b.label == label).click().run()


def answer_all_questions(at, answers: dict):
    """Keep answering until the results appear. Unlisted questions get 'skip'."""
    for _ in range(30):
        # Question widgets have keys like "ans_age"; the language picker and search box don't
        questions = [w for w in [*at.radio, *at.text_input] if (w.key or "").startswith("ans_")]
        if not questions:
            break
        widget = questions[0]
        value = str(answers.get(widget.key.removeprefix("ans_"), "skip"))
        if widget in list(at.radio):
            widget.set_value(value)
        else:
            widget.input(value)
        press(at, "Next")
    return at


def test_full_conversation_shows_results():
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.text_area[0].input("I am a 75 year old man from a city")
    press(at, "Start")
    answer_all_questions(at, {"category": "general", "has_bank_account": "yes",
                              "has_girl_child_under_10": "no", "wants_to_start_business": "no",
                              "owns_pucca_house": "yes", "is_income_tax_payer": "no"})
    assert not at.exception
    titles = [e.label for e in at.expander]
    assert any("Ayushman" in label and "ELIGIBLE" in label for label in titles)


def test_search_tab():
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.text_input[-1].input("free gas cylinder").run()
    assert any("Ujjwala" in m.value for m in at.markdown)


def test_hindi_page():
    at = AppTest.from_file(APP, default_timeout=30).run()
    next(r for r in at.radio if r.key is None).set_value("हिंदी").run()
    assert at.title[0].value == "सरकारी योजना खोजक"
