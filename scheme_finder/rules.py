"""The deterministic eligibility engine. Plain Python, no AI, fully testable.

Every condition gives one of three answers:
    True  -> the person meets it
    False -> the person fails it
    None  -> we don't know yet (field not answered, or answered "don't know")

A scheme is then:
    not_eligible  if any condition is False
    eligible      if every condition is True
    maybe         otherwise (no failures, but something is still unknown)
"""

from .profile import FIELDS, UNKNOWN

ELIGIBLE, MAYBE, NOT_ELIGIBLE = "eligible", "maybe", "not_eligible"


def _known(profile: dict, field: str):
    value = profile.get(field)
    return None if value is None or value == UNKNOWN else value


def check_condition(cond: dict, profile: dict) -> bool | None:
    """Check one condition. 'any_of' means at least one child must be True."""
    if "any_of" in cond:
        answers = [check_condition(child, profile) for child in cond["any_of"]]
        if any(a is True for a in answers):
            return True
        if all(a is False for a in answers):
            return False
        return None

    value = _known(profile, cond["field"])
    if value is None:
        return None
    op, target = cond["op"], cond.get("value")
    if op == "eq":
        return value == target
    if op == "in":
        return value in target
    if op == "gte":
        return value >= target
    if op == "lte":
        return value <= target
    if op == "between":
        return target[0] <= value <= target[1]
    if op == "is_true":
        return value is True
    if op == "is_false":
        return value is False
    raise ValueError(f"Unknown operator: {op}")


def fields_in(cond: dict) -> list[str]:
    if "any_of" in cond:
        return [f for child in cond["any_of"] for f in fields_in(child)]
    return [cond["field"]]


def evaluate_scheme(scheme: dict, profile: dict, lang: str = "en") -> dict:
    """Return a result dict: status, the reasons, and what we still need to ask."""
    met, failed, unknown_fields = [], [], []
    for cond in scheme["conditions"]:
        label = cond["label"].get(lang, cond["label"]["en"])
        answer = check_condition(cond, profile)
        if answer is True:
            met.append(label)
        elif answer is False:
            failed.append(label)
        else:
            unknown_fields += [f for f in fields_in(cond) if _known(profile, f) is None]

    if failed:
        status = NOT_ELIGIBLE
    elif unknown_fields:
        status = MAYBE
    else:
        status = ELIGIBLE

    return {
        "id": scheme["id"],
        "name": scheme["name"].get(lang, scheme["name"]["en"]),
        "status": status,
        "met": met,
        "failed": failed,
        "unknown_fields": list(dict.fromkeys(unknown_fields)),  # de-duplicate, keep order
        "benefit": scheme["benefit"].get(lang, scheme["benefit"]["en"]),
        "documents": scheme["documents"],
        "manual_checks": scheme["manual_checks"].get(lang, []),
        "link": scheme["link"],
    }


def evaluate_all(schemes: list[dict], profile: dict, lang: str = "en") -> list[dict]:
    order = {ELIGIBLE: 0, MAYBE: 1, NOT_ELIGIBLE: 2}
    results = [evaluate_scheme(s, profile, lang) for s in schemes]
    return sorted(results, key=lambda r: order[r["status"]])


def next_question(schemes: list[dict], profile: dict) -> str | None:
    """Pick the question that helps decide the most undecided schemes.

    Only fields never asked are candidates (a "don't know" is not asked again).
    Ties go to the field listed first in FIELDS. None means we are done.
    """
    votes: dict[str, int] = {}
    for scheme in schemes:
        result = evaluate_scheme(scheme, profile)
        if result["status"] != MAYBE:
            continue  # already decided, no need to ask anything for it
        for field in result["unknown_fields"]:
            if field not in profile:
                votes[field] = votes.get(field, 0) + 1
    if not votes:
        return None
    field_order = list(FIELDS)
    return max(votes, key=lambda f: (votes[f], -field_order.index(f)))


def eligible_ids(results: list[dict]) -> list[str]:
    return [r["id"] for r in results if r["status"] == ELIGIBLE]
