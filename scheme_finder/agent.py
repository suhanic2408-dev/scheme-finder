"""The conversational agent, built as a LangGraph state graph.

One call to graph.invoke(state) handles one user turn:

    record_answer -> check -> (ask | report) -> END

    record_answer : store the user's last message in the profile
    check         : run the rules on every scheme, pick the most useful next question
    ask           : put that question in the state for the UI to show
    report        : no useful questions left, so mark the conversation done

The graph never calls an LLM by itself. The decision logic is plain Python
(rules.py), so it is fast, free and gives the same answer every time.
If LangGraph is not installed, SimpleGraph runs the same node functions in a loop.
"""

from typing import Any, TypedDict

from .extract import extract_profile
from .profile import parse_answer, question_text
from .rules import evaluate_all, next_question
from .schemes import load_schemes


class AgentState(TypedDict, total=False):
    profile: dict            # facts we know about the person
    lang: str                # "en" or "hi"
    pending_field: str | None  # the question we asked last turn
    user_message: str | None   # what the user typed this turn
    question: str | None       # the question to show now
    results: list[dict]        # latest eligibility results
    done: bool
    error: str | None          # set when we could not understand the answer


# ---------- nodes: each takes the state and returns the keys it changes ----------

def record_answer(state: AgentState) -> dict:
    profile = dict(state.get("profile", {}))
    message = state.get("user_message")
    field = state.get("pending_field")
    if message is None:
        return {"profile": profile, "error": None}
    if field is None:
        # First turn: free-text introduction, e.g. "I am a 60 year old farmer"
        profile.update({k: v for k, v in extract_profile(message).items() if k not in profile})
        return {"profile": profile, "user_message": None, "error": None}
    value = parse_answer(field, message)
    if value is None:
        return {"profile": profile, "user_message": None, "error": "retry"}
    profile[field] = value
    return {"profile": profile, "user_message": None, "pending_field": None, "error": None}


def check(state: AgentState) -> dict:
    schemes = load_schemes()
    profile = state.get("profile", {})
    results = evaluate_all(schemes, profile, state.get("lang", "en"))
    # On a bad answer, ask the same question again
    field = state.get("pending_field") if state.get("error") else next_question(schemes, profile)
    return {"results": results, "pending_field": field}


def route(state: AgentState) -> str:
    return "ask" if state.get("pending_field") else "report"


def ask(state: AgentState) -> dict:
    return {"question": question_text(state["pending_field"], state.get("lang", "en")), "done": False}


def report(state: AgentState) -> dict:
    return {"question": None, "done": True}


# ---------- wiring ----------

class SimpleGraph:
    """Fallback with the same .invoke() as a compiled LangGraph graph."""

    def invoke(self, state: AgentState) -> AgentState:
        state = {**state}
        for node in (record_answer, check):
            state.update(node(state))
        state.update(ask(state) if route(state) == "ask" else report(state))
        return state


def build_graph(use_langgraph: bool = True) -> Any:
    if use_langgraph:
        try:
            from langgraph.graph import END, START, StateGraph
        except ImportError:
            use_langgraph = False
    if not use_langgraph:
        return SimpleGraph()

    graph = StateGraph(AgentState)
    graph.add_node("record_answer", record_answer)
    graph.add_node("check", check)
    graph.add_node("ask", ask)
    graph.add_node("report", report)
    graph.add_edge(START, "record_answer")
    graph.add_edge("record_answer", "check")
    graph.add_conditional_edges("check", route, {"ask": "ask", "report": "report"})
    graph.add_edge("ask", END)
    graph.add_edge("report", END)
    return graph.compile()


def run_with_answers(answers: dict, lang: str = "en", intro: str | None = None,
                     use_langgraph: bool = True, max_turns: int = 30) -> AgentState:
    """Drive the agent with prepared answers (used by tests and the MCP server).

    Any question whose field is not in `answers` is answered "skip".
    """
    graph = build_graph(use_langgraph)
    state: AgentState = graph.invoke({"profile": {}, "lang": lang, "user_message": intro})
    asked = []
    while not state.get("done") and len(asked) < max_turns:
        field = state["pending_field"]
        asked.append(field)
        reply = str(answers.get(field, "skip"))
        state = graph.invoke({**state, "user_message": reply})
    state["asked"] = asked
    return state
