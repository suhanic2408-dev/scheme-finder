"""The questions we can ask, and how to turn a typed answer into a clean value.

A "profile" is a plain dict such as {"age": 34, "gender": "female"}.
- A missing key means we have not asked yet.
- The value UNKNOWN means the person said "don't know", so we never ask again.
"""

import re

UNKNOWN = "unknown"

# Order matters: when two questions are equally useful, the earlier one is asked first.
FIELDS: dict[str, dict] = {
    "age": {
        "type": "int",
        "q": {"en": "What is your age in years?", "hi": "आपकी उम्र कितने साल है?"},
    },
    "gender": {
        "type": "choice",
        "choices": ["male", "female", "other"],
        "q": {"en": "Gender? (male / female / other)", "hi": "लिंग? (पुरुष / महिला / अन्य)"},
    },
    "occupation": {
        "type": "choice",
        "choices": ["farmer", "student", "unorganised_worker", "salaried", "business", "unemployed", "other"],
        "q": {
            "en": "What do you do? (farmer / student / unorganised_worker / salaried / business / unemployed / other)",
            "hi": "आप क्या काम करते हैं? (किसान / छात्र / मजदूर / नौकरी / व्यवसाय / बेरोजगार / अन्य)",
        },
    },
    "category": {
        "type": "choice",
        "choices": ["general", "obc", "sc", "st"],
        "q": {"en": "Social category? (general / obc / sc / st)", "hi": "सामाजिक वर्ग? (सामान्य / ओबीसी / एससी / एसटी)"},
    },
    "area": {
        "type": "choice",
        "choices": ["rural", "urban"],
        "q": {"en": "Do you live in a rural or urban area?", "hi": "आप गाँव (ग्रामीण) में रहते हैं या शहर में?"},
    },
    "annual_family_income": {
        "type": "money",
        "q": {
            "en": "Total family income per year in rupees? (e.g. 250000 or 2.5 lakh)",
            "hi": "परिवार की कुल सालाना आय कितने रुपये है? (जैसे 250000 या 2.5 लाख)",
        },
    },
    "monthly_income": {
        "type": "money",
        "q": {"en": "Your own monthly income in rupees?", "hi": "आपकी अपनी मासिक आय कितने रुपये है?"},
    },
    "has_bank_account": {"type": "bool", "q": {"en": "Do you have a bank or post office savings account?", "hi": "क्या आपका बैंक या डाकघर में बचत खाता है?"}},
    "is_income_tax_payer": {"type": "bool", "q": {"en": "Do you (or anyone in your family) pay income tax?", "hi": "क्या आप (या परिवार में कोई) आयकर भरते हैं?"}},
    "poor_household": {"type": "bool", "q": {"en": "Is your household poor (BPL or priority ration card)?", "hi": "क्या आपका परिवार गरीब है (बीपीएल या प्राथमिकता राशन कार्ड)?"}},
    "owns_farmland": {"type": "bool", "q": {"en": "Does your family own farm land in its name?", "hi": "क्या आपके परिवार के नाम पर खेती की जमीन है?"}},
    "is_govt_employee": {"type": "bool", "q": {"en": "Is anyone in your family a serving or retired government employee?", "hi": "क्या परिवार में कोई सरकारी कर्मचारी या सेवानिवृत्त है?"}},
    "has_lpg_connection": {"type": "bool", "q": {"en": "Does your household already have an LPG gas connection?", "hi": "क्या आपके घर में पहले से एलपीजी गैस कनेक्शन है?"}},
    "owns_pucca_house": {"type": "bool", "q": {"en": "Does anyone in your family own a pucca house anywhere in India?", "hi": "क्या परिवार में किसी के पास भारत में कहीं पक्का घर है?"}},
    "has_epf_nps_esic": {"type": "bool", "q": {"en": "Are you covered by EPF, ESIC or NPS?", "hi": "क्या आप ईपीएफ, ईएसआईसी या एनपीएस में हैं?"}},
    "has_girl_child_under_10": {"type": "bool", "q": {"en": "Are you the parent or guardian of a girl under 10?", "hi": "क्या आप 10 साल से कम उम्र की बेटी के माता-पिता या अभिभावक हैं?"}},
    "wants_to_start_business": {"type": "bool", "q": {"en": "Do you want to start a new business?", "hi": "क्या आप नया व्यवसाय शुरू करना चाहते हैं?"}},
    "is_loan_defaulter": {"type": "bool", "q": {"en": "Have you defaulted on any bank loan?", "hi": "क्या आप किसी बैंक लोन के डिफॉल्टर हैं?"}},
    "passed_class_10": {"type": "bool", "q": {"en": "Have you passed Class 10?", "hi": "क्या आपने कक्षा 10 पास की है?"}},
}

# Words people type, mapped to the clean value. Hindi and Hinglish included.
SYNONYMS = {
    "yes": True, "y": True, "true": True, "haan": True, "han": True, "ha": True, "हाँ": True, "हां": True, "ji": True,
    "no": False, "n": False, "false": False, "nahi": False, "nahin": False, "नहीं": False, "ना": False,
    "m": "male", "man": "male", "पुरुष": "male", "purush": "male",
    "f": "female", "woman": "female", "महिला": "female", "mahila": "female", "स्त्री": "female",
    "अन्य": "other",
    "किसान": "farmer", "kisan": "farmer",
    "छात्र": "student", "छात्रा": "student", "student": "student",
    "मजदूर": "unorganised_worker", "mazdoor": "unorganised_worker", "labourer": "unorganised_worker",
    "worker": "unorganised_worker", "unorganised": "unorganised_worker", "unorganized_worker": "unorganised_worker",
    "नौकरी": "salaried", "job": "salaried", "व्यवसाय": "business", "बेरोजगार": "unemployed",
    "सामान्य": "general", "ओबीसी": "obc", "एससी": "sc", "एसटी": "st",
    "गाँव": "rural", "गांव": "rural", "ग्रामीण": "rural", "village": "rural", "gaon": "rural",
    "शहर": "urban", "शहरी": "urban", "city": "urban", "town": "urban", "shahar": "urban",
}
DONT_KNOW = {"skip", "dont know", "don't know", "not sure", "pata nahi", "पता नहीं", "?", ""}


def parse_money(text: str) -> int | None:
    """'2.5 lakh' -> 250000, '15k' -> 15000, '1,20,000' -> 120000."""
    t = text.lower().replace(",", "").strip()
    m = re.search(r"(\d+(?:\.\d+)?)\s*(lakh|lac|lakhs|लाख|l|k|thousand|हजार|crore|cr|करोड़)?", t)
    if not m:
        return None
    number = float(m.group(1))
    unit = m.group(2) or ""
    multiplier = {"lakh": 1e5, "lac": 1e5, "lakhs": 1e5, "लाख": 1e5, "l": 1e5,
                  "k": 1e3, "thousand": 1e3, "हजार": 1e3,
                  "crore": 1e7, "cr": 1e7, "करोड़": 1e7}.get(unit, 1)
    return int(number * multiplier)


def parse_answer(field: str, text: str):
    """Turn what the user typed into a clean value.

    Returns UNKNOWN for "don't know", or None if we could not understand it
    (the caller then asks again).
    """
    spec = FIELDS[field]
    t = str(text).strip().lower()
    if t in DONT_KNOW:
        return UNKNOWN
    mapped = SYNONYMS.get(t, t)

    if spec["type"] == "bool":
        return mapped if isinstance(mapped, bool) else None
    if spec["type"] == "int":
        m = re.search(r"\d+", t)
        return int(m.group()) if m and 0 < int(m.group()) < 120 else None
    if spec["type"] == "money":
        return parse_money(t)
    if spec["type"] == "choice":
        return mapped if mapped in spec["choices"] else None
    return None


def question_text(field: str, lang: str = "en") -> str:
    return FIELDS[field]["q"].get(lang, FIELDS[field]["q"]["en"])
