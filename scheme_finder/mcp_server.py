"""MCP server: lets AI assistants (Claude Desktop, Claude Code, ...) use the finder as tools.

Run:  python -m scheme_finder.mcp_server      (talks MCP over stdin/stdout)

Tools:
    find_schemes(query, top_k)        -> schemes matching a description
    check_eligibility(profile, lang)  -> status of every scheme + the next question to ask
"""

from mcp.server.mcpserver import MCPServer

from .profile import FIELDS, question_text
from .retriever import get_retriever
from .rules import evaluate_all, next_question
from .schemes import load_schemes

server = MCPServer(
    name="scheme-finder",
    instructions=("Finds Indian government schemes. Call check_eligibility with what you know about the "
                  "person; if it returns next_question, ask the person that and call it again."),
)


def find_schemes(query: str, top_k: int = 3) -> list[dict]:
    """Search schemes by a plain description, e.g. 'pension for street vendors' or 'बेटी की पढ़ाई'."""
    return get_retriever().search(query, k=top_k)


def check_eligibility(profile: dict, lang: str = "en") -> dict:
    """Check every scheme against a profile.

    profile keys (all optional): age, gender, occupation, category, area, annual_family_income,
    monthly_income, and yes/no fields such as has_bank_account or is_income_tax_payer.
    Returns results plus next_question (None when nothing more is needed).
    """
    clean = {k: v for k, v in profile.items() if k in FIELDS}
    schemes = load_schemes()
    field = next_question(schemes, clean)
    return {
        "results": evaluate_all(schemes, clean, lang),
        "next_question": {"field": field, "text": question_text(field, lang)} if field else None,
        "ignored_keys": sorted(set(profile) - set(clean)),
    }


# Register the plain functions as tools (kept as plain functions so tests can call them directly)
server.tool()(find_schemes)
server.tool()(check_eligibility)


if __name__ == "__main__":
    server.run()
