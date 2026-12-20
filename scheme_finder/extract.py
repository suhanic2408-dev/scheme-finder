"""Pull profile facts out of a free-text sentence.

"I am a 28 year old SC woman, a student from a village"
    -> {"age": 28, "category": "sc", "gender": "female", "occupation": "student", "area": "rural"}

Two ways:
1. extract_with_rules(): regular expressions. Always available, used in tests.
2. extract_with_llm():   OPTIONAL. Uses Claude if the `anthropic` package is installed
                         and credentials are set. Falls back to rules on any problem.
The LLM only fills in profile fields; it never decides eligibility. That stays in rules.py.
"""

import json
import os
import re

from .profile import FIELDS

KEYWORDS = {
    "gender": {"female": ["woman", "female", "girl", "lady", "mahila", "महिला"],
               "male": ["man", "male", "boy", "purush", "पुरुष"]},
    "occupation": {"farmer": ["farmer", "kisan", "किसान", "farming"],
                   "student": ["student", "studying", "छात्र", "छात्रा", "college"],
                   "unorganised_worker": ["labourer", "labour", "mazdoor", "मजदूर", "vendor", "construction worker", "domestic worker"],
                   "salaried": ["salaried", "employee", "naukri", "नौकरी"],
                   "business": ["business", "shop", "dukaan", "व्यवसाय"],
                   "unemployed": ["unemployed", "jobless", "बेरोजगार"]},
    "category": {"sc": ["sc", "scheduled caste", "एससी", "अनुसूचित जाति"],
                 "st": ["st", "scheduled tribe", "एसटी", "अनुसूचित जनजाति"],
                 "obc": ["obc", "ओबीसी"],
                 "general": ["general", "सामान्य"]},
    "area": {"rural": ["village", "rural", "gaon", "गाँव", "गांव"],
             "urban": ["city", "urban", "town", "shahar", "शहर"]},
}


def _pattern(word: str) -> str:
    # Whole-word match for English ("man" must not match "woman" or "manager").
    # Hindi words are matched as plain substrings.
    return rf"\b{re.escape(word)}\b" if word.isascii() else re.escape(word)


def extract_with_rules(text: str) -> dict:
    t = text.lower()
    found: dict = {}
    m = re.search(r"(\d{1,3})\s*(?:years?|yrs?|year-old|साल|वर्ष)", t)
    if m and 0 < int(m.group(1)) < 120:
        found["age"] = int(m.group(1))
    for field, options in KEYWORDS.items():
        for value, words in options.items():
            if any(re.search(_pattern(w), t) for w in words):
                found[field] = value
                break
    return found


def _schema() -> dict:
    props = {}
    for name, spec in FIELDS.items():
        if spec["type"] == "bool":
            props[name] = {"type": ["boolean", "null"]}
        elif spec["type"] in ("int", "money"):
            props[name] = {"type": ["integer", "null"]}
        else:
            props[name] = {"type": ["string", "null"], "enum": spec["choices"] + [None]}
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


def extract_with_llm(text: str) -> dict:
    """Optional: ask Claude to fill profile fields. Returns {} fields it is unsure about."""
    try:
        import anthropic  # optional dependency
    except ImportError:
        return extract_with_rules(text)
    try:
        client = anthropic.Anthropic()
        response = client.beta.messages.create(
            model=os.getenv("SCHEME_FINDER_MODEL", "claude-opus-5-5"),
            max_tokens=2000,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",  # if the model declines, the API retries on a fallback model
            output_config={"effort": "low", "format": {"type": "json_schema", "schema": _schema()}},
            system=("Extract facts about the person from their message (English, Hindi or Hinglish). "
                    "Use null for anything they did not clearly say. Do not guess."),
            messages=[{"role": "user", "content": text}],
        )
        if response.stop_reason == "refusal":
            return extract_with_rules(text)
        raw = next(b.text for b in response.content if b.type == "text")
        return {k: v for k, v in json.loads(raw).items() if v is not None and k in FIELDS}
    except Exception:  # no key, no network, bad response: the app must still work
        return extract_with_rules(text)


def extract_profile(text: str, use_llm: bool | None = None) -> dict:
    """Use the LLM only when asked to (flag or SCHEME_FINDER_USE_LLM=1)."""
    if use_llm is None:
        use_llm = os.getenv("SCHEME_FINDER_USE_LLM") == "1"
    return extract_with_llm(text) if use_llm else extract_with_rules(text)
