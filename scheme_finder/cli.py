"""Command-line chat.

    python -m scheme_finder                 # English chat
    python -m scheme_finder --lang hi       # Hindi chat
    python -m scheme_finder --search "pension for workers"
"""

import argparse

from .agent import build_graph
from .i18n import t
from .retriever import get_retriever


def format_results(results: list[dict], lang: str = "en", show_not_eligible: bool = False) -> str:
    lines = []
    for r in results:
        if r["status"] == "not_eligible" and not show_not_eligible:
            continue
        lines.append(f"\n[{t(r['status'], lang)}] {r['name']}")
        lines.append(f"  {t('benefit', lang)}: {r['benefit']}")
        lines += [f"  + {t('meets', lang)}: {m}" for m in r["met"]]
        lines += [f"  - {t('fails', lang)}: {f}" for f in r["failed"]]
        if r["unknown_fields"]:
            lines.append(f"  ? {t('unknown', lang)}: {', '.join(r['unknown_fields'])}")
        if r["status"] != "not_eligible":
            lines.append(f"  {t('documents', lang)}: {', '.join(r['documents'])}")
            lines += [f"  ! {t('check', lang)}: {c}" for c in r["manual_checks"]]
            lines.append(f"  {t('apply', lang)}: {r['link']}")
    n = sum(r["status"] == "eligible" for r in results)
    lines.append(f"\n{t('summary', lang, n=n)}\n{t('disclaimer', lang)}")
    return "\n".join(lines)


def chat(lang: str = "en", show_all: bool = False) -> None:
    graph = build_graph()
    intro = input(t("welcome", lang) + "\n> ").strip()
    state = graph.invoke({"profile": {}, "lang": lang, "user_message": intro or None})
    while not state.get("done"):
        if state.get("error"):
            print(t("retry", lang))
        answer = input(f"{state['question']}\n> ")
        state = graph.invoke({**state, "user_message": answer})
    print(format_results(state["results"], lang, show_all))


def main() -> None:
    try:
        _main()
    except (EOFError, KeyboardInterrupt):
        print("\nBye!")


def _main() -> None:
    parser = argparse.ArgumentParser(description="Find government schemes you are eligible for.")
    parser.add_argument("--lang", choices=["en", "hi"], default="en")
    parser.add_argument("--search", help="search schemes by keywords instead of chatting")
    parser.add_argument("--all", action="store_true", help="also show schemes you don't qualify for")
    args = parser.parse_args()
    if args.search:
        for hit in get_retriever().search(args.search, k=5):
            print(f"{hit['score']:.3f}  {hit['name']}")
    else:
        chat(args.lang, args.all)


if __name__ == "__main__":
    main()
